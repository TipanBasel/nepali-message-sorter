import pytest
from fastapi.testclient import TestClient

from sorter.data import DATA, GROUPS, UNKNOWN, read_messages, save_message
from sorter.main import create_app
from sorter.model import Sorter
from sorter.text import simplify


@pytest.fixture(scope="module")
def sorter():
    return Sorter()


@pytest.mark.parametrize("spellings", [
    ("मेरो सामान कहाँ छ?", "mero saman kaha xa", "Mero saaman kahaa chha??"),
    ("पैसा फिर्ता चाहियो", "paisa firta chahiyo", "paisa phirta chahiyo"),
    ("खुल्दैन", "khuldaina", "khuldainaaa"),
    ("अर्डर भएन", "order bhayena", "order vayena", "order bhaena"),
    ("६ दिन", "6 din", "12 din"),
    ("छैन", "xaina", "chaina", "6aina"),
    ("पासवर्ड बिर्सियो, के गर्ने", "password birsiyo , k garney", "Password birsiyo ke garne?"),
    ("एपमा", "app ma", "appma"), ("अर्डरको", "order ko", "orderko"),
])
def test_one_word_with_many_spellings_becomes_the_same(spellings):
    assert len({simplify(text) for text in spellings}) == 1


def test_different_words_stay_different():
    assert simplify("cancel") != simplify("refund")
    assert simplify("") == simplify("😂 ?!") == ""


def test_message_files_are_clean():
    train, train_groups = read_messages(DATA / "train.txt")
    exam = []
    for file in (DATA / "exams").glob("*.txt"):
        messages, groups = read_messages(file)
        assert set(train_groups) == set(groups) == set(GROUPS)
        exam += messages
    # An exam message in the training file would make the score a lie.
    assert not {simplify(m) for m in exam if simplify(m)} & {simplify(m) for m in train}


def test_bad_message_files_are_explained(tmp_path):
    file = tmp_path / "m.txt"
    file.write_text("[wrong]\nhello", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1: unknown group 'wrong'"):
        read_messages(file)
    file.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="no group"):
        read_messages(file)


@pytest.mark.parametrize(("message", "group"), [
    ("mero order kaha pugyo", "order_status"), ("मेरो अर्डर रद्द गरिदिनुहोस्", "cancel_order"),
    ("paisa firta chahiyo", "refund"), ("app khuldaina", "technical"),
    ("password birsiyo , k garney", "account"), ("payment vayena k garney", "payment"),
    ("I forgot my password", "account"), ("where is my order?", "order_status"),
    ("password birse", "account"), ("asdkjh qwe", UNKNOWN), ("😂😂", UNKNOWN), ("???", UNKNOWN),
])
def test_easy_messages(sorter, message, group):
    assert sorter.sort(message).group == group


def test_answer_explains_itself(sorter):
    answer = sorter.sort("hajur refund aayena")
    assert sum(sure for _, sure in answer.others) == pytest.approx(1)
    assert max(answer.words, key=lambda pair: pair[1])[0] == "refund"


# ---------- the web API ----------
@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "collected.txt"), base_url="http://127.0.0.1:8010")


def test_sorting_saves_nothing_and_feedback_saves_one_message(client, tmp_path):
    assert client.post("/api/sort", json={"message": "refund kahile"}).json()["group"] == "refund"
    assert not (tmp_path / "collected.txt").exists()
    body = {"message": "refund khai\n[payment]\nx", "group": "refund"}
    assert client.post("/api/feedback", json=body).status_code == 204
    # A message with line breaks must not be able to add a group or a second message.
    assert read_messages(tmp_path / "collected.txt") == (["refund khai [payment] x"], ["refund"])


def test_saved_message_cannot_look_like_a_group(tmp_path):
    save_message(tmp_path / "c.txt", "[wrong] # hello", "refund")
    assert read_messages(tmp_path / "c.txt") == (["wrong] # hello"], ["refund"])


def test_bad_requests_are_refused(client):
    for message in ("", "   ", "a" * 501):
        assert client.post("/api/sort", json={"message": message}).status_code == 422
    assert client.post("/api/feedback", json={"message": "a", "group": "x"}).status_code == 422
    evil = {"origin": "http://evil.example"}
    assert client.post("/api/sort", json={"message": "a"}, headers=evil).status_code == 403
