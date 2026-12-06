import greenco_ai_evolution_campaign


def test_capability_subjects_are_split_to_librarian_limits():
    capabilities = [
        "capability_" + str(index) + "_" + ("x" * 35)
        for index in range(24)
    ]

    subjects = greenco_ai_evolution_campaign._capability_subjects(capabilities)

    assert subjects
    assert all(len(subject) <= 240 for subject in subjects)
    flattened = ", ".join(subject.removeprefix("Capability practice: ") for subject in subjects)
    for capability in capabilities:
        assert capability in flattened
