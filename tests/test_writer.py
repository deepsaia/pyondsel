"""Unit tests for the ASMT writer + trajectory parser (fast, no solver invocation)."""

from pyondsel.asmt_solver import AsmtSolver, rotation_matrix
from pyondsel.asmt_writer import AsmtWriter


def test_writer_indents_with_tabs():
    text = AsmtWriter().label(0, "A").label(1, "B").label(2, "C").text()
    assert text == "A\n\tB\n\t\tC\n"


def test_writer_vector_has_trailing_tab():
    # OndselSolver emits numeric rows with a trailing tab; the reader relies on it.
    text = AsmtWriter().vector(1, (1.0, 2.0, 3.0)).text()
    assert text == "\t1.0\t2.0\t3.0\t\n"


def test_writer_matrix_writes_each_row():
    text = AsmtWriter().matrix(0, ((1, 0, 0), (0, 1, 0), (0, 0, 1))).text()
    assert text == "1\t0\t0\t\n0\t1\t0\t\n0\t0\t1\t\n"


def test_writer_formats_bool_as_lowercase():
    assert AsmtWriter().scalar(0, True).text() == "true\n"


def test_rotation_matrix_identity_for_zero_angles():
    r = rotation_matrix((0.0, 0.0, 0.0))
    assert r == [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def test_rotation_matrix_z_ninety_degrees():
    import math
    r = rotation_matrix((0.0, 0.0, math.pi / 2))
    # +90deg about Z maps local +X (1,0,0) to world +Y (0,1,0).
    assert abs(r[0][0]) < 1e-9 and abs(r[1][0] - 1.0) < 1e-9


def test_parser_reads_times_and_partseries():
    # A hand-built solved-output snippet matching real OndselSolver: the TimeSeries carries a leading
    # "Input" column (the assembly/reference pose) BOTH in the Time row (labelled with the text
    # "Input") AND as a numeric sample in every part row. The parser must drop that column from the
    # part rows via the Time-row column mask, so the part samples align 1:1 with the time samples
    # (no off-by-one lag). Here 7.7 is the reference/Input sample that must be dropped.
    solved = (
        "OndselSolver\nAssembly\n\tName\n\t\tX\n"
        "TimeSeries\n"
        "Number\tInput\t1\t2\t3\n"
        "Time\tInput\t0.0\t0.5\t1.0\n"
        "PartSeries\t/X/Bar\n"
        "X\t7.7\t1.0\t2.0\t3.0\t\n"
        "Y\t7.7\t0.0\t0.0\t0.0\t\n"
        "Z\t7.7\t0.0\t0.0\t0.0\t\n"
        "Bryantx\t7.7\t0.0\t0.0\t0.0\t\n"
        "Bryanty\t7.7\t0.0\t0.0\t0.0\t\n"
        "Bryantz\t7.7\t0.1\t0.2\t0.3\t\n"
    )
    trajectory = AsmtSolver()._parse(solved)
    assert trajectory.times == [0.0, 0.5, 1.0]
    bar = trajectory.parts["/X/Bar"]
    assert bar.frame_count() == len(trajectory.times)
    assert bar.positions == [(1.0, 0.0, 0.0), (2.0, 0.0, 0.0), (3.0, 0.0, 0.0)]
    assert bar.bryant_angles[2] == (0.0, 0.0, 0.3)
