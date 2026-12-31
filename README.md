# GitHub reviewer

See your GitHub the way a busy hiring leader sees it, then fix what matters most.

It has four parts:

1. **`review_github.py`** collects the facts: missing bio, dead README links, code with no tests, files that may hold secrets, commits that show your private email.
2. **`skill/SKILL.md`** tells an AI agent how to read the work itself, score it, and rank the fixes.
3. **[`RUBRIC.md`](RUBRIC.md)** is the rubric I used to decide who to look at first in a campus hiring drive.
4. **[`VIBE_ROUND.md`](VIBE_ROUND.md)** is the next step I designed: a 90-minute round where people build an app with AI and connect real APIs.

```sh
python3 review_github.py your-username
```

No install, no login, no dependencies. It only reads public data, and it never runs anyone's code.

## Why I built it

I have 11 years in business and product roles, and my GitHub showed almost none of it: no name, no bio, two repos. Most advice for GitHub profiles is written for students. It rewards activity: more commits, more badges, more projects.

A senior profile is read differently. The questions are who used it, what did you decide, and what happened when it broke. So real use and judgement carry more than half of the score here.

## Where the method comes from

I first made a [rubric for hiring student builders](RUBRIC.md). It reads the code before the claims, treats building with AI as a plus, and ignores stars and commit counts. Then I tried to use it on experienced people, starting with me, and it did not fit. It says users are not expected. For a senior person, users are the point. So I kept the checks and changed the weights.

## What it found on my own profile

I used the method on my own GitHub first. It found things I had stopped seeing, and I fixed them:

- My best story, an agent that approved a leave request as me, was buried in an image. It is now on my profile page.
- A privacy promise in my app did not mention that some browser voices may work online. The app now says so.
- Two agent instructions I had published had safety gaps. Both are closed.
- My tests could fail without telling anyone. Now a failure stops the run.

## Why the script gives no score

A script can count files. It cannot tell a hard problem from an easy one. If it gave a number, people would improve the number. So the script reports facts, and a reader makes the judgement.

## Tests

```sh
python3 -m unittest discover -s tests    # no internet needed
```

## Limits

- An AI score changes from run to run. Use it to find problems, not as a grade.
- The script checks the 12 most recently updated repos (change with `--repos`), and the last 100 commits of each.
- It finds risky files by name only, in the current version. Use [gitleaks](https://github.com/gitleaks/gitleaks) to scan your full history.
- It cannot see private work, which is where most senior people's best work is.
- The script and skill are for self-review. Do not reject a candidate on their output. In hiring, the rubric only set the order. People decided.

I am an operator, not a career developer. Claude Code wrote the script. I set the questions, the weights and the rules.

MIT licence.
