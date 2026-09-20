from types import SimpleNamespace

from apps.desks.layout import CELL, build_plan


def desk(code, x=None, y=None, rotation=0):
    return SimpleNamespace(
        code=code, map_x=x, map_y=y, map_rotation=rotation,
        has_map_position=x is not None and y is not None,
    )


def positions(plan):
    return {p.desk.code: (p.x, p.y, p.auto) for p in plan.placements}


def test_desks_without_coordinates_fill_a_grid():
    plan = build_plan([desk(f"A-{n}") for n in range(5)], columns=3)

    assert positions(plan) == {
        "A-0": (0, 0, True), "A-1": (1, 0, True), "A-2": (2, 0, True),
        "A-3": (0, 1, True), "A-4": (1, 1, True),
    }
    assert (plan.columns, plan.rows) == (3, 2)


def test_placed_desks_keep_position_and_others_go_below():
    plan = build_plan([desk("A", 4, 2), desk("B"), desk("C", 0, 0)], columns=3)

    assert positions(plan) == {"A": (4, 2, False), "C": (0, 0, False), "B": (0, 4, True)}
    assert plan.columns == 5 and plan.has_auto


def test_second_desk_on_the_same_cell_is_placed_automatically():
    plan = build_plan([desk("A", 1, 1), desk("B", 1, 1)], columns=2)

    assert positions(plan)["B"] == (0, 3, True)


def test_rotated_desk_swaps_width_and_height():
    plan = build_plan([desk("A", 0, 0), desk("B", 1, 0, rotation=90)], columns=2)
    straight, rotated = plan.placements

    assert (straight.width, straight.height) == (rotated.height, rotated.width)
    assert rotated.cx == CELL + CELL // 2


def test_empty_zone_has_empty_plan():
    plan = build_plan([], columns=4)

    assert plan.placements == [] and plan.rows == 1
