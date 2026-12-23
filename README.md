# Nepali Message Sorter

Reads a customer's message and finds what they want: refund, order status, payment problem and so
on. It understands Nepali script, Roman Nepali, English, and a mix of them.

![The page sorts "password birsiyo , k garney" as "Account or login", in English and Nepali](docs/screenshot.jpg)

It runs on your own computer. No paid API, no key, and messages are not sent anywhere.

## Why it is not simple

People write one Nepali word in many ways: `छैन`, `chhaina`, `chaina`, `xaina`, `6aina`. A normal
model sees five different words. This program first changes them all to one simple form, so it can
learn from far fewer examples. In the same way `garney` and `garne`, or `पासवर्ड` and `password`, become one word.

## How it works

1. `sorter/text.py` changes Nepali script to Roman letters and joins common spellings and English loanwords.
2. TF-IDF turns the message into numbers, using parts of words (2 to 5 letters) and whole words.
3. Logistic regression, trained on 837 messages, gives a probability for each group.
4. If the best probability is below 35%, it says **Not sure** instead of guessing.
5. The page shows which words helped. A person can correct the answer, and the correction is saved.

Groups: order status, cancel order, refund, payment, technical problem, account, product question,
talk to a person, and "unknown" for messages that are not about the shop.

## How accurate is it?

Four exams were kept out of training. This is what the page does with them:

| Exam | Right group, version 1 | Right group, version 2 | Wrong group, version 2 |
|---|---|---|---|
| English | 17 of 32 | **24 of 32** | 0 |
| Nepali script | 28 of 32 | **27 of 32** | 3 |
| Mixed, free spelling | 31 of 32 | **31 of 32** | 0 |
| First exam (all kinds) | 52 of 64 | **57 of 64** | 1 |
| **All** | 128 of 160 (80%) | **139 of 160 (87%)** | 4 (2.5%) |

The other 17 requests got "Not sure". Unrelated messages refused: 23 of 28 (version 1: 26 of 28).

- The English, Nepali and mixed exams were written before version 2. Version 2 was measured on them once.
- The first exam's mistakes were already studied, so it is less fair than the other three.
- 8 of the 36 mixed messages are close to a training message, so that score is a little too good.
- Four models were compared by cross-validation, and the best one there was chosen (85.1%).

**Please read these numbers with care.** No message here is from a real customer.
They were written for this project with the help of an AI assistant, by the same author, so they are
more alike than real messages. The score on real messages will probably be lower. All results are in
`data/results_version1.txt` and `data/results_version2.txt`.

## Run it (Windows, Python 3.11 or newer)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn sorter.main:app --port 8010
```

Open http://127.0.0.1:8010. The model trains when the program starts, in less than a second.

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m sorter.evaluate data/exams
```

## Improve it with real messages

- Add messages to `data/train.txt` below the right group, then start the program again.
- Corrections from the page go to `data/collected.txt`. Git ignores this file, because real messages
  can hold private details. Measure the model on them with
  `python -m sorter.evaluate data/collected.txt`.

## Limits

- It knows only 8 kinds of request, and gives one group for each message.
- It is weakest on English sentences with new words.
- It looks at letters, not meaning. "Is the site down?" in new words can be missed.
- No login. It is for one person on one computer.
