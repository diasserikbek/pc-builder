from backend.engine.compatibility import (
    check_build,
    check_display,
    check_memory_type,
    check_psu_connectors,
    check_psu_wattage,
    check_ram_capacity,
    check_ram_slots,
    check_socket,
    check_ssd_slot,
    required_psu_w,
)
from backend.engine.parts import Build


def codes(problems):
    return [p.code for p in problems]


def build_from(parts, **names):
    """A build made from fixture part names, e.g. build_from(parts, cpu="AMD Ryzen 5 7600", ...)."""
    return Build(**{slot: parts[name] for slot, name in names.items()})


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


# --- RAM slots and capacity -------------------------------------------------


def test_two_modules_in_four_slots_fit(good_build):
    assert check_ram_slots(good_build) == []


def test_four_modules_on_a_two_slot_board_is_too_many(good_build, parts):
    build = good_build.model_copy(
        update={
            "motherboard": parts["ASRock A520M-HVS"],
            "ram": parts["Kingston FURY Beast DDR4 4x8GB 3200MHz"],
        }
    )

    problems = check_ram_slots(build)

    assert codes(problems) == ["too_many_ram_modules"]
    assert "4 modules" in problems[0].message
    assert "2 RAM slots" in problems[0].message


def test_ram_under_the_board_limit_fits(good_build):
    assert check_ram_capacity(good_build) == []


def test_ram_exactly_at_the_board_limit_fits(good_build, parts):
    # 2 x 32 GB = 64 GB, and the A520M-HVS supports up to 64 GB.
    build = good_build.model_copy(
        update={
            "motherboard": parts["ASRock A520M-HVS"],
            "ram": parts["G.Skill Flare X5 DDR5 2x32GB 6000MHz"],
        }
    )
    assert check_ram_capacity(build) == []


def test_ram_over_the_board_limit_is_too_much(good_build, parts):
    big_kit = parts["G.Skill Flare X5 DDR5 2x32GB 6000MHz"].model_copy(update={"modules": 4})
    build = good_build.model_copy(
        update={"motherboard": parts["ASRock A520M-HVS"], "ram": big_kit}
    )

    problems = check_ram_capacity(build)

    assert codes(problems) == ["ram_over_capacity"]
    assert "128 GB" in problems[0].message
    assert "64 GB" in problems[0].message


# --- Display ----------------------------------------------------------------


def test_cpu_graphics_without_a_gpu_can_show_a_picture(good_build):
    assert check_display(good_build) == []


def test_f_cpu_without_a_gpu_has_no_display(good_build, parts):
    build = good_build.model_copy(update={"cpu": parts["Intel Core i5-12400F"]})
    assert codes(check_display(build)) == ["no_display_output"]


def test_f_cpu_with_a_gpu_can_show_a_picture(good_build, parts):
    build = good_build.model_copy(
        update={
            "cpu": parts["Intel Core i5-12400F"],
            "gpu": parts["Sapphire PULSE Radeon RX 7600 8GB"],
        }
    )
    assert check_display(build) == []


# --- PSU wattage ------------------------------------------------------------


def test_required_psu_without_a_gpu_is_load_plus_headroom(good_build):
    # (65 W CPU + 75 W rest of system) x 1.3 = 182 W
    assert required_psu_w(good_build) == 182


def test_required_psu_is_at_least_the_gpu_recommendation(good_build, parts):
    build = good_build.model_copy(update={"gpu": parts["Sapphire PULSE Radeon RX 7800 XT 16GB"]})
    # Load with headroom is 524 W, but AMD recommends 700 W for this card.
    assert required_psu_w(build) == 700


def test_required_psu_can_be_above_the_gpu_recommendation(good_build, parts):
    build = good_build.model_copy(
        update={
            "cpu": parts["Intel Core i7-14700K"],
            "gpu": parts["MSI GeForce RTX 3050 VENTUS 2X 6G OC"],
        }
    )
    # (125 + 70 + 75) x 1.3 = 351 W, more than the card's 300 W recommendation.
    assert required_psu_w(build) == 351


def test_psu_exactly_at_the_requirement_is_enough(good_build, parts):
    build = good_build.model_copy(
        update={
            "gpu": parts["Sapphire PULSE Radeon RX 7600 8GB"],
            "psu": parts["DeepCool PK550D 550W"],
        }
    )
    assert required_psu_w(build) == 550
    assert check_psu_wattage(build) == []


def test_450w_psu_with_a_big_gpu_is_too_weak(good_build, parts):
    build = good_build.model_copy(
        update={
            "gpu": parts["Sapphire PULSE Radeon RX 7800 XT 16GB"],
            "psu": parts["Aerocool VX PLUS 450W"],
        }
    )

    problems = check_psu_wattage(build)

    assert codes(problems) == ["psu_too_weak"]
    assert "450 W" in problems[0].message
    assert "700 W" in problems[0].message


# --- PSU connectors ---------------------------------------------------------


def test_no_gpu_needs_no_power_cables(good_build):
    assert check_psu_connectors(good_build) == []


def test_12vhpwr_gpu_on_a_psu_without_12vhpwr(good_build, parts):
    build = good_build.model_copy(
        update={
            "gpu": parts["GIGABYTE GeForce RTX 5070 Ti WINDFORCE OC 16G"],
            "psu": parts["Cooler Master MWE Gold 750 V2"],
        }
    )
    assert codes(check_psu_connectors(build)) == ["missing_12vhpwr"]


def test_12vhpwr_gpu_on_a_psu_with_12vhpwr(good_build, parts):
    build = good_build.model_copy(
        update={
            "gpu": parts["GIGABYTE GeForce RTX 5070 Ti WINDFORCE OC 16G"],
            "psu": parts["be quiet! Pure Power 12 M 850W"],
        }
    )
    assert check_psu_connectors(build) == []


def test_gpu_needing_more_8pin_cables_than_the_psu_has(good_build, parts):
    build = good_build.model_copy(
        update={
            "gpu": parts["Sapphire PULSE Radeon RX 7800 XT 16GB"],
            "psu": parts["Aerocool VX PLUS 450W"],
        }
    )
    assert codes(check_psu_connectors(build)) == ["not_enough_pcie_connectors"]


# --- SSD slot ---------------------------------------------------------------


def test_m2_ssd_on_a_board_with_m2_slots(good_build):
    assert check_ssd_slot(good_build) == []


def test_m2_ssd_on_a_board_without_m2_slots(good_build):
    board = good_build.motherboard.model_copy(update={"m2_slots": 0})
    build = good_build.model_copy(update={"motherboard": board})
    assert codes(check_ssd_slot(build)) == ["no_m2_slot"]


def test_25in_ssd_on_a_board_with_sata_ports(good_build, parts):
    build = good_build.model_copy(update={"ssd": parts["Samsung 870 EVO 500GB"]})
    assert check_ssd_slot(build) == []


def test_25in_ssd_on_a_board_without_sata_ports(good_build, parts):
    board = good_build.motherboard.model_copy(update={"sata_ports": 0})
    build = good_build.model_copy(
        update={"motherboard": board, "ssd": parts["Samsung 870 EVO 500GB"]}
    )
    assert codes(check_ssd_slot(build)) == ["no_sata_port"]


# --- Whole build ------------------------------------------------------------


def test_good_build_has_no_problems(good_build):
    assert check_build(good_build) == []


def test_high_end_gaming_build_has_no_problems(parts):
    build = build_from(
        parts,
        cpu="AMD Ryzen 7 7800X3D",
        motherboard="GIGABYTE B650 AORUS ELITE AX",
        ram="G.Skill Flare X5 DDR5 2x32GB 6000MHz",
        gpu="GIGABYTE GeForce RTX 5070 Ti WINDFORCE OC 16G",
        psu="be quiet! Pure Power 12 M 850W",
        ssd="WD Black SN850X 2TB",
    )
    assert check_build(build) == []


def test_check_build_reports_every_problem(good_build, parts):
    # The Ryzen 5 5600 is AM4 (wrong socket) and has no integrated graphics.
    build = good_build.model_copy(update={"cpu": parts["AMD Ryzen 5 5600"]})
    assert codes(check_build(build)) == ["socket_mismatch", "no_display_output"]
