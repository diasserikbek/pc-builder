from backend.engine.compatibility import check_memory_type, check_socket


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


def test_matching_memory_types_have_no_problems(good_build):
    assert check_memory_type(good_build) == []


def test_ddr4_ram_on_ddr5_board_is_a_memory_type_mismatch(good_build, parts):
    build = good_build.model_copy(
        update={"ram": parts["Kingston FURY Beast DDR4 2x16GB 3600MHz"]}
    )

    problems = check_memory_type(build)

    assert [p.code for p in problems] == ["memory_type_mismatch"]
    assert "Kingston FURY Beast DDR4 2x16GB 3600MHz" in problems[0].message
    assert "MSI PRO B650M-A WIFI" in problems[0].message


def test_ddr4_ram_on_ddr4_intel_board_has_no_problems(good_build, parts):
    build = good_build.model_copy(
        update={
            "cpu": parts["Intel Core i5-14400"],
            "motherboard": parts["MSI PRO B760M-A DDR4"],
            "ram": parts["Kingston FURY Beast DDR4 2x16GB 3600MHz"],
        }
    )
    assert check_memory_type(build) == []
