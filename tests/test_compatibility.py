from backend.engine.compatibility import check_socket


def test_matching_sockets_have_no_problems(good_build):
    assert check_socket(good_build) == []


def test_am4_cpu_on_am5_board_is_a_socket_mismatch(good_build, parts):
    build = good_build.model_copy(update={"cpu": parts["AMD Ryzen 5 5600"]})

    problems = check_socket(build)

    assert [p.code for p in problems] == ["socket_mismatch"]
    assert "AMD Ryzen 5 5600" in problems[0].message
    assert "MSI PRO B650M-A WIFI" in problems[0].message


def test_intel_cpu_on_intel_board_has_no_problems(good_build, parts):
    build = good_build.model_copy(
        update={
            "cpu": parts["Intel Core i5-14400"],
            "motherboard": parts["MSI PRO B760M-A DDR4"],
        }
    )
    assert check_socket(build) == []
