"""One fact about MND, Doddie Weir or Doddie Aid for each day of January, with where it came from.

Checked against the sources on 1 January 2027. Life-expectancy figures are left out on purpose.
"""
_FOUNDATION = "https://www.myname5doddie.co.uk"
LEARN = f"{_FOUNDATION}/understanding-mnd/learn-about-mnd/"
HISTORY = f"{_FOUNDATION}/about-us/our-history-and-founder/"
DODDIE_AID = f"{_FOUNDATION}/take-action/doddie-aid/about-doddie-aid/"
RESEARCH = (f"{_FOUNDATION}/news-and-stories/"
            "targeting-mnd-from-multiple-angles-our-latest-research-investments/")
TWO_MILLION = f"{_FOUNDATION}/news-and-stories/doddie-aid-hits-two-million-again/"
NHS = "https://www.nhs.uk/conditions/motor-neurone-disease/"
MND_ASSOCIATION = ("https://www.mndassociation.org/sites/default/files/public/2026-02/"
                   "MND%20Association%20guide%20for%20journalists%202026.pdf")
MND_SMART = ("https://usher.ed.ac.uk/edinburgh-clinical-trials/our-studies/"
             "all-current-studies/mnd-smart")
TOFERSEN = ("https://www.uhs.nhs.uk/departments/brain-spine-and-nerves/"
            "wessex-neurological-centre/neurology/neuromuscular-wermans/"
            "about-tofersen-for-motor-neurone-disease-mnd")

# FACTS[0] is for 1 January.
FACTS = [
    ("MND is short for motor neurone disease. It damages the nerves that carry messages from "
     "the brain to the muscles.", LEARN),
    ("Doddie Aid was started in 2021 by Rob Wainwright, a former Scotland captain and "
     "Doddie’s teammate.", DODDIE_AID),
    ("Six people in the UK are diagnosed with MND every day.", MND_ASSOCIATION),
    ("Up to 5,000 adults in the UK are living with MND at any one time.", LEARN),
    ("Doddie Weir won 61 caps for Scotland and toured South Africa with the Lions in 1997.",
     HISTORY),
    ("Doddie Aid has raised over £8 million for MND research since 2021.", DODDIE_AID),
    ("There is no cure for MND yet, but treatment can ease symptoms and help people have the "
     "best quality of life possible.", NHS),
    ("ALS is the most common type of MND. Some other countries use ALS as the name more often "
     "than MND.", LEARN),
    ("Over 120,000 people have taken part in Doddie Aid since 2021, logging more than "
     "12 million miles between them.", DODDIE_AID),
    ("There are four main types of MND. Each affects different parts of the body, "
     "particularly in the early stages.", NHS),
    ("MND affects movement, but it does not affect a person’s sight, hearing or sense of "
     "touch.", MND_ASSOCIATION),
    ("My Name’5 Doddie Foundation has committed over £24 million to MND research.", RESEARCH),
    ("Adults of any age can get MND, but it usually affects people over 50.", NHS),
    ("My Name’5 Doddie Foundation has funded 45 research projects, working with experts "
     "around the world.", RESEARCH),
    ("MND affects everyone differently. Not everyone gets all the symptoms, and the pace of "
     "change varies.", NHS),
    ("Doddie was diagnosed with MND in December 2016. Within a year he had launched his "
     "foundation to fund research.", HISTORY),
    ("About 1 in 10 people with MND have a family history of it.", NHS),
    ("A medicine called riluzole can help slow down ALS, the most common type of MND.", NHS),
    ("For 98% of people living with MND, there have been no new treatment options in decades. "
     "Research can change that.", LEARN),
    ("MND-SMART is a UK trial that tests more than one MND drug at a time, to help find "
     "treatments that work.", MND_SMART),
    ("Some MND trials test medicines already approved for other diseases. This is called "
     "repurposing.", MND_SMART),
    ("More than 8 in 10 people with MND have changes to their speech.", MND_ASSOCIATION),
    ("Speech and language therapists help people with MND to keep communicating, with "
     "techniques and equipment.", NHS),
    ("In July 2025 the UK regulator approved tofersen, a drug for a rare inherited form that "
     "affects around 2% of people with MND.", TOFERSEN),
    ("Two new MND research projects are studying targets already known from cancer research, "
     "which could speed up the route to treatment.", RESEARCH),
    ("Scientists in Edinburgh are looking for ways to protect the junction where nerves "
     "connect to muscles.", RESEARCH),
    ("Early signs of MND can include a weak grip, tripping and muscle twitches. Other "
     "conditions can cause these too, so see a GP.", NHS),
    ("It takes a team to support someone with MND, including specialist nurses, neurologists, "
     "physiotherapists and occupational therapists.", NHS),
    ("Around 1 in 300 people will die from MND. That is why research matters.", LEARN),
    ("Doddie’s message was: “MND isn’t incurable, it’s just underfunded.”", HISTORY),
    ("“There’s no finish line for this until we find a cure.” Rob Wainwright, founder of "
     "Doddie Aid", TWO_MILLION),
]


def for_day(day):
    return FACTS[day.day - 1][0]
