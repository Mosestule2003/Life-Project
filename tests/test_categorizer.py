from cfo_engine.categorizer import TransactionCategorizer


def test_known_merchants():
    c = TransactionCategorizer()
    assert c.categorize("Starbucks") == ("Food", "Coffee")
    assert c.categorize("Netflix") == ("Subscriptions", "Streaming")
    assert c.categorize("Uber Eats") == ("Food", "Delivery")
    assert c.categorize("OpenAI") == ("Startup", "OpenAI")


def test_keyword_matching():
    c = TransactionCategorizer()
    assert c.categorize("Unknown Place", "rent payment")[0] == "Housing"
    assert c.categorize("Unknown", "tuition fee")[0] == "Tuition"


def test_unknown():
    c = TransactionCategorizer()
    cat, sub = c.categorize("Random Store XYZ")
    assert cat == "Other"
    assert sub is None
