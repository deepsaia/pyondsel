// pybind11 bindings for OndselSolver (the FreeCAD 1.0 Assembly multibody/kinematics engine).
//
// We bind at the ASMT (assembly-with-motion text) level, the solver's own stable, tested entry
// point, rather than its ~318-header object graph. solve_asmt(text) parses an ASMT model, runs the
// kinematic solve, and returns the solved ASMT text (which carries the per-part TimeSeries). This is
// the exact sequence ASMTAssembly::runFile uses, built via the CREATE<> factory (the plain With()
// constructor skips post-construction init and segfaults).

#include <pybind11/pybind11.h>

#include <atomic>
#include <cctype>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <streambuf>
#include <string>
#include <vector>

#include "ASMTAssembly.h"
#include "CREATE.h"

namespace py = pybind11;
using namespace MbD;

// OndselSolver writes progress to std::cout/std::cerr with no logging seam. To keep the vendored
// source pristine (so it stays trivially upgradeable) we redirect both streams for the duration of a
// solve via this RAII guard, discarding the noise. Callers who want the log can opt in later.
class StreamSilencer {
public:
    StreamSilencer()
        : out_prev_(std::cout.rdbuf(sink_.rdbuf())), err_prev_(std::cerr.rdbuf(sink_.rdbuf())) {}
    ~StreamSilencer()
    {
        std::cout.rdbuf(out_prev_);
        std::cerr.rdbuf(err_prev_);
    }
    StreamSilencer(const StreamSilencer&) = delete;
    StreamSilencer& operator=(const StreamSilencer&) = delete;

private:
    std::ostringstream sink_;
    std::streambuf* out_prev_;
    std::streambuf* err_prev_;
};

// A process-unique temp path for the solved-ASMT round-trip. ASMTAssembly serializes only to an
// ofstream (outputFile), so we write there and read it back; the counter avoids collisions across
// concurrent solve_asmt calls.
static std::filesystem::path unique_temp_asmt()
{
    static std::atomic<std::uint64_t> counter{0};
    const std::uint64_t n = counter.fetch_add(1);
    return std::filesystem::temp_directory_path() /
           ("pyondsel_" + std::to_string(n) + ".asmt");
}

// The top-level series sections OndselSolver appends to a SOLVED file (the recorded trajectory). A
// file that has been solved and saved carries these after the AnimationParameters block; they are
// not part of the input model, so we drop them to recover the pristine input before re-solving.
static bool is_solved_series_marker(const std::string& line)
{
    return line == "TimeSeries" || line.rfind("AssemblySeries", 0) == 0
        || line.rfind("PartSeries", 0) == 0 || line.rfind("JointSeries", 0) == 0
        || line.rfind("MotionSeries", 0) == 0;
}

// Normalize a legacy Smalltalk numeric literal in a motion expression: OndselSolver's older writer
// emits doubles with a trailing 'd' (e.g. "2.0d*pi*time"), which the current SymbolicParser does not
// accept -- it silently yields NO motion. Strip a 'd' that follows a digit and precedes a non-alnum
// (so "2.0d*pi" -> "2.0*pi") without touching identifiers like "rad" or "id".
static std::string normalize_expression(const std::string& expr)
{
    std::string out;
    out.reserve(expr.size());
    for (size_t i = 0; i < expr.size(); ++i) {
        const char c = expr[i];
        const bool prev_digit = !out.empty() && (std::isdigit(static_cast<unsigned char>(out.back()))
                                                 || out.back() == '.');
        const bool next_nonalnum = (i + 1 >= expr.size())
            || !std::isalnum(static_cast<unsigned char>(expr[i + 1]));
        if ((c == 'd' || c == 'D') && prev_digit && next_nonalnum) {
            continue;  // drop the double-suffix
        }
        out.push_back(c);
    }
    return out;
}

// Validate the ASMT text shape and return the model lines (header + "Assembly" stripped, as runFile
// does), with any trailing solved-series blocks removed and legacy motion expressions normalized.
// Throws std::invalid_argument with a clear message on anything malformed. Rejecting bad input HERE,
// before handing it to the solver, is what keeps a library call from segfaulting the whole Python
// process: the solver's parser is not defensive, so we are.
static std::vector<std::string> validated_model_lines(const std::string& asmt_text)
{
    std::istringstream stream(asmt_text);
    std::string line;
    std::vector<std::string> lines;
    while (std::getline(stream, line)) {
        // Normalize CRLF -> LF so Windows-authored ASMT parses identically.
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        lines.push_back(line);
    }
    if (lines.empty()) {
        throw std::invalid_argument("ASMT text is empty");
    }
    const bool header_freecad =
        lines[0] == "freeCAD: 3D CAD with Motion Simulation  by  askoh.com";
    const bool header_ondsel = lines[0] == "OndselSolver";
    if (!header_freecad && !header_ondsel) {
        throw std::invalid_argument(
            "ASMT text must start with the header line 'OndselSolver' (or the freeCAD header)");
    }
    lines.erase(lines.begin());
    if (lines.empty() || lines[0] != "Assembly") {
        throw std::invalid_argument("ASMT text must have an 'Assembly' block after the header");
    }
    lines.erase(lines.begin());
    // Drop any trailing solved-trajectory series (this file was solved + saved); keep only the model.
    for (size_t i = 0; i < lines.size(); ++i) {
        if (is_solved_series_marker(lines[i])) {
            lines.resize(i);
            break;
        }
    }
    if (lines.empty()) {
        throw std::invalid_argument("ASMT 'Assembly' block is empty");
    }
    // Normalize legacy 'd'-suffixed numbers inside RotationZ / TranslationZ motion expressions.
    for (size_t i = 1; i < lines.size(); ++i) {
        const std::string& prev = lines[i - 1];
        if (prev.find("RotationZ") != std::string::npos
            || prev.find("TranslationZ") != std::string::npos) {
            lines[i] = normalize_expression(lines[i]);
        }
    }
    return lines;
}

// Parse an ASMT model, run the kinematic solve, and serialize the solved assembly (with its
// TimeSeries) back to text. std::cout/cerr are silenced for the solve; C++ exceptions from the
// solver are surfaced to Python as exceptions (see the module registration) rather than crashing.
static std::string solve_asmt(const std::string& asmt_text)
{
    std::vector<std::string> lines = validated_model_lines(asmt_text);

    StreamSilencer silence;
    auto assembly = CREATE<ASMTAssembly>::With();
    assembly->setFilename("pyondsel");
    assembly->parseASMT(lines);
    assembly->runKINEMATIC();

    // ASMTAssembly serializes only to a file (outputFile writes the "OndselSolver" header + the full
    // assembly + the solved TimeSeries). Round-trip through a unique temp file, then read it back.
    const std::filesystem::path out_path = unique_temp_asmt();
    assembly->outputFile(out_path.string());
    std::ifstream in(out_path);
    if (!in) {
        std::error_code ec;
        std::filesystem::remove(out_path, ec);
        throw std::runtime_error("pyondsel: could not read the solved ASMT output file");
    }
    std::ostringstream buffer;
    buffer << in.rdbuf();
    in.close();
    std::error_code ec;
    std::filesystem::remove(out_path, ec);
    return buffer.str();
}

PYBIND11_MODULE(_pyondsel, m)
{
    m.doc() = "Python bindings for OndselSolver (multibody kinematics / MBD).";

    // Surface C++ solver failures as a dedicated Python exception, so callers can catch
    // pyondsel.SolveError rather than a bare RuntimeError. std::invalid_argument keeps mapping to
    // Python ValueError (pybind11's default) for malformed-input errors.
    static py::exception<std::runtime_error> solve_error(m, "SolveError");

    m.def(
        "solve_asmt",
        [](const std::string& asmt_text) {
            try {
                return solve_asmt(asmt_text);
            } catch (const std::invalid_argument&) {
                throw;  // -> Python ValueError (bad input)
            } catch (const std::exception& e) {
                throw std::runtime_error(std::string("OndselSolver failed: ") + e.what());
            }
        },
        py::arg("asmt_text"),
        "Run the kinematic solve on an ASMT assembly-with-motion text; return solved ASMT text "
        "(carrying the per-part TimeSeries). Raises ValueError on malformed ASMT, SolveError if "
        "the solver fails.");
}
