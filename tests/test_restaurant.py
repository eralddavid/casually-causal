from analyze import adjustment_set, check_implications, estimate, load_dag
from simulate import OUTCOME, simulate, true_effects

DF = simulate(n=20_000, seed=3)
TRUTH = true_effects()
FIXED = load_dag("dags/restaurant.dagitty")
WRONG = load_dag("dags/restaurant_wrong.dagitty")


def test_adjustment_sets_come_from_the_graph():
    assert adjustment_set(FIXED, "visit_days_3plus", OUTCOME) == ["lives_nearby", "loyalty_member"]
    assert adjustment_set(FIXED, "loyalty_member", OUTCOME) == []
    assert adjustment_set(WRONG, "group_booking_month_1", OUTCOME) == []


def test_fixed_graph_recovers_true_effects():
    for x in ["loyalty_member", "visit_days_3plus", "group_booking_month_1"]:
        assert abs(estimate(DF, FIXED, x, OUTCOME).ipw - TRUTH[x]) < 0.03, x


def test_wrong_graph_creates_a_fake_lever():
    e = estimate(DF, WRONG, "group_booking_month_1", OUTCOME)
    assert e.ipw > 0.05 and e.ipw_p < 0.001
    assert abs(TRUTH["group_booking_month_1"]) < 0.005


def test_data_rejects_the_wrong_graph_and_accepts_the_fixed_one():
    assert not check_implications(DF, WRONG)["holds"].all()
    assert check_implications(DF, FIXED)["holds"].all()
