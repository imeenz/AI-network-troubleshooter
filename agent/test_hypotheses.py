from agent.hypotheses import HypothesisGenerator


def test_internet_incident_generates_network_hypotheses():
    generator = HypothesisGenerator()

    hypotheses = generator.generate(
        "Internet access is unavailable."
    )

    names = {hypothesis.name for hypothesis in hypotheses}

    assert "Interface failure" in names
    assert "Gateway failure" in names
    assert "DNS failure" in names
    assert "Routing failure" in names


def test_dns_incident_generates_dns_hypothesis():
    generator = HypothesisGenerator()

    hypotheses = generator.generate(
        "DNS resolution is not working."
    )

    names = {hypothesis.name for hypothesis in hypotheses}

    assert "DNS failure" in names


def test_unknown_incident_has_fallback_hypothesis():
    generator = HypothesisGenerator()

    hypotheses = generator.generate(
        "Something strange is happening."
    )

    assert len(hypotheses) == 1
    assert hypotheses[0].name == "Unknown network failure"
