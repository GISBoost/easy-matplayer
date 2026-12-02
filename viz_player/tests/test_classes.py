from viz_classes import OTHER, class_key


def test_pt_driver_has_own_class_but_plans_win():
    assert class_key("pt_regio_U4_1", "veh_1", None) == "pt"
    assert class_key("pt_x", "v", {"pt_x": "person"}) == "person"
    assert class_key("12345", "12345", None) == OTHER
