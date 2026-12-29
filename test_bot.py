import bot

def test_refusals():
    for q in ["What is the salary package for JD01?", "What CTC does Acme Labs offer?",
              "When is the Bluepeak interview?", "Give me the interview date for JD05"]:
        assert bot.answer(q) == bot.REFUSE, q

def test_eligibility():
    assert bot.eligibility("JD01", 8, "CSE", 0).startswith("Meets")
    assert bot.eligibility("JD01", 5, "CSE", 0).startswith("Not eligible")

def test_gap():
    assert "Spring Boot" in bot.skill_gap("JD01", ["java", "sql"])

def test_prep_questions_not_refused():
    for q in ["What is a package in Java?", "SQL query for the second highest salary", "Explain OOP"]:
        assert bot.guard(q) is None, q
