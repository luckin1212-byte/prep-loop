"""DEMO DATA — entirely fictional companies, people, projects and numbers.

Every row created here has data_origin='demo'. Nothing here describes the real user.
Seeding always uses the offline heuristic provider so it never calls external APIs.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from .. import config
from ..db import dumps
from ..models import (Achievement, AnswerVersion, Case, CaseFramework, CaseMetric, Framework, Industry, Interview,
                      InterviewQuestionInstance, JobDescription, KeyNumber, LearningProgress, ImprovementPattern, Metric,
                      PracticeAttempt, Project, Relation, ResearchDocument, ResearchFact, Story, ReviewSchedule)
from ..services import indexing, interviews as iv_svc, practice, prep
from .reference import seed_reference

D = "demo"
TODAY = datetime.now(timezone.utc).date()


def _d(days_ago: int) -> date:
    return TODAY - timedelta(days=days_ago)


def _dt(days_ago: int) -> datetime:
    return datetime.combine(_d(days_ago), datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=10)


# ───────────────────────────── experience ─────────────────────────────
PROJECTS = [
    {"key": "rides", "title": "Northwind Rides — University City Launch", "company_name": "Northwind Rides (fictional)", "industry": "Ride-hailing",
     "start_date": "2024-02", "end_date": "2024-09",
     "summary": "Launched a two-sided ride-hailing marketplace in a mid-size university city: driver supply build-up, rider acquisition, "
                "campus campaigns and a referral program.",
     "my_role": "Growth & Operations Associate in a 5-person launch team; owned driver acquisition funnel and campus campaigns."},
    {"key": "eats", "title": "Larkspur Eats — Checkout Conversion", "company_name": "Larkspur Eats (fictional)", "industry": "Food Delivery",
     "start_date": "2023-06", "end_date": "2023-11",
     "summary": "Redesigned the food-delivery checkout flow and fee transparency to reduce cart abandonment.",
     "my_role": "Product Analyst intern embedded with the checkout squad (PM, designer, 3 engineers)."},
    {"key": "pagewell", "title": "Pagewell Audio — Retention Analytics", "company_name": "Pagewell Audio (fictional)", "industry": "Audiobooks",
     "start_date": "2024-10", "end_date": "2024-12",
     "summary": "Course consulting project analysing month-2 churn of an audiobook subscription and recommending lifecycle interventions.",
     "my_role": "Team of 4 students; I led the cohort analysis and the final recommendation section."},
]

CASES = [
    {"project": "rides", "title": "Driver Acquisition Funnel for a New-City Launch", "category": "Growth", "subcategory": "Acquisition",
     "project_date": "Feb–May 2024", "industry": "Ride-hailing", "ownership_type": "individual",
     "business_context": "Northwind Rides was entering a new university city with zero drivers. Rider demand depended on ETAs under 8 minutes.",
     "problem": "Driver sign-ups were high but only a small share completed onboarding (documents + vehicle inspection), so active supply lagged plan.",
     "objective": "Reach 300 active drivers before the public launch date.",
     "kpis": "Applications, onboarding completion rate, cost per activated driver, first-week trips per driver.",
     "my_role": "I owned the driver funnel end-to-end: channel budget, onboarding flow changes, and weekly reporting to the city lead.",
     "ownership": "Individually owned funnel analysis and onboarding changes; inspection-center partnership negotiated by the city lead.",
     "research": "Called 40 drop-off applicants; most cited the in-person inspection appointment and document upload errors.",
     "hypothesis": "Reducing onboarding friction would lift completion more cheaply than buying more applications.",
     "strategy": "Shift budget from paid social to referral + campus job boards; add weekend inspection slots; fix document upload UX.",
     "alternatives": "Raising the sign-up bonus (rejected: raises cost for all drivers and doesn't fix the drop-off step).",
     "execution": "Ran weekly funnel reviews, A/B tested an SMS reminder sequence, and launched 'inspection Saturdays' with a partner garage.",
     "challenges": "Inspection partner capacity; fraudulent referral attempts.",
     "decisions": "Prioritized fixing completion over top-of-funnel spend after the drop-off interviews.",
     "results": "Onboarding completion rose from 31% to 52% in 6 weeks; reached 320 active drivers before launch; cost per activated driver fell 38%.",
     "lessons": "Talk to drop-offs before buying more traffic; the bottleneck is rarely where spend is going.",
     "competencies": ["Data-Driven Decision Making", "Execution", "Ownership", "Structured Problem Solving"],
     "job_functions": ["Growth", "Strategy & Operations", "Marketing"], "verification_status": "verified",
     "metrics": ["Cost per Acquisition", "Conversion Rate", "Supply Utilization"], "frameworks": ["Funnel Optimization", "A/B Testing", "Root Cause Analysis"]},
    {"project": "rides", "title": "Campus Rider Acquisition & Referral Program", "category": "Marketing", "subcategory": "User Acquisition",
     "project_date": "May–Sep 2024", "industry": "Ride-hailing", "ownership_type": "team",
     "business_context": "After supply was ready, the city needed rider demand concentrated near campus to keep drivers busy.",
     "problem": "Paid social CPA for first ride was high and riders acquired through coupons churned quickly.",
     "objective": "Acquire first-ride riders at a lower CPA while improving 4-week retention.",
     "kpis": "CPA (first ride), 4-week rider retention, referral rate, viral coefficient.",
     "my_role": "Co-designed the referral mechanic with the marketing manager and ran campus ambassador operations.",
     "ownership": "Team: referral design was joint; I owned ambassador ops and campaign reporting.",
     "strategy": "Give-get referral credits redeemable only after the referee's second ride; ambassadors at dorm move-in week.",
     "alternatives": "Blanket first-ride discount codes (rejected: attracted one-time users).",
     "execution": "Launched referral in-app, recruited 12 ambassadors, ran move-in week pop-ups.",
     "results": "First-ride CPA dropped from $18 to $11 for campus riders; referral rate reached 9% of active riders.",
     "lessons": "Tie incentives to the behavior you want (second ride), not just the first conversion.",
     "competencies": ["Creativity", "Commercial Awareness", "Execution", "Stakeholder Management"],
     "job_functions": ["Marketing", "Growth"], "verification_status": "verified",
     "metrics": ["Cost per Acquisition", "Referral Rate", "Viral Coefficient", "Retention Rate"], "frameworks": ["Referral Loops", "Incentive Design", "STP"]},
    {"project": "rides", "title": "Night-time Supply-Demand Balancing", "category": "Strategy & Operations", "subcategory": "Supply-Demand Optimization",
     "project_date": "Jul–Sep 2024", "industry": "Ride-hailing", "ownership_type": "team",
     "business_context": "Weekend nights had long rider wait times while weekday afternoons had idle drivers.",
     "problem": "Fill rate on Friday/Saturday 22:00–02:00 was far below other hours.",
     "objective": "Raise late-night fill rate without increasing total incentive spend.",
     "kpis": "Fill rate, rider ETA, driver utilization, incentive cost per completed trip.",
     "my_role": "Built the hourly supply-demand heatmap and proposed shifting guarantees from afternoons to late nights.",
     "ownership": "Analysis mine; incentive changes approved and launched by the city lead.",
     "strategy": "Reallocate hourly earnings guarantees to late-night windows; message drivers 2 hours ahead with expected demand.",
     "execution": "Two-week pilot on weekends.",
     "results": "Late-night fill rate improved from 64% to 78% during the pilot (company dashboard, Aug 2024). Another deck reports 76%.",
     "lessons": "Reallocation beats new spend when demand is predictable.",
     "competencies": ["Analytical Thinking", "Business Acumen", "Strategic Thinking"], "job_functions": ["Strategy & Operations", "Data & Analytics", "Growth"],
     "verification_status": "requires_verification",
     "metrics": ["Fill Rate", "Supply Utilization", "Supply-Demand Balance"], "frameworks": ["Unit Economics", "Root Cause Analysis"]},
    {"project": "eats", "title": "Checkout Fee Transparency Experiment", "category": "Product Management", "subcategory": "Conversion Optimization",
     "project_date": "Jul–Oct 2023", "industry": "Food Delivery", "ownership_type": "team",
     "business_context": "Larkspur Eats showed service and delivery fees only on the last checkout step.",
     "problem": "Cart abandonment at the final step was the largest funnel leak.",
     "objective": "Reduce final-step abandonment without lowering take rate.",
     "kpis": "Checkout conversion, AOV, take rate, CSAT.",
     "my_role": "Analysed the funnel in SQL, sized the opportunity, and wrote the experiment analysis plan with the PM.",
     "ownership": "Analysis and experiment readout were mine; design and build by the squad.",
     "hypothesis": "Showing an all-in price estimate on the cart page reduces surprise at the last step.",
     "strategy": "A/B test fee estimate on cart page vs. control.",
     "execution": "Two-week A/B test, 50/50 split, guardrail on AOV and take rate.",
     "results": "Checkout conversion +3.1 percentage points (statistically significant); no significant change in AOV.",
     "lessons": "Price surprise is a trust problem, not a price problem.",
     "competencies": ["Data-Driven Decision Making", "Analytical Thinking", "User Empathy", "Product Sense"],
     "job_functions": ["Product Management", "Data & Analytics", "Growth"], "verification_status": "verified",
     "metrics": ["Conversion Rate", "Average Order Value", "Take Rate"], "frameworks": ["A/B Testing", "Experiment Design", "User Flow"]},
    {"project": "pagewell", "title": "Month-2 Churn Cohort Analysis", "category": "Data & Analytics", "subcategory": "Cohort Analysis",
     "project_date": "Oct–Dec 2024", "industry": "Audiobooks", "ownership_type": "team",
     "business_context": "Pagewell Audio's subscription had strong trial starts but heavy churn after the first paid month.",
     "problem": "Leadership didn't know whether churn was driven by content, price, or onboarding.",
     "objective": "Identify the drivers of month-2 churn and recommend interventions.",
     "kpis": "Month-2 retention, credits used in month 1, listening hours.",
     "my_role": "Led the cohort analysis in Python and wrote the recommendation section.",
     "ownership": "Team project (4 students); cohort analysis mine.",
     "strategy": "Cohort by acquisition channel and first-month credit usage.",
     "results": "Subscribers who never redeemed their first credit churned at ~2x the rate of those who did (dataset provided by course). Recommendation: guided first-title onboarding.",
     "lessons": "Activation (first credit) predicts retention better than channel.",
     "competencies": ["Analytical Thinking", "Data-Driven Decision Making", "Communication"],
     "job_functions": ["Data & Analytics", "Growth", "Product Management"], "verification_status": "unverified",
     "metrics": ["Cohort Retention", "Churn Rate", "Activation Rate"], "frameworks": ["Cohort Analysis", "AARRR"]},
]

STORIES = [
    ("Driver Acquisition Funnel for a New-City Launch", "Driver Acquisition Strategy", "Talking to drop-offs to find the onboarding bottleneck",
     "Tell me about a time you used data to change a plan.", ["Data-Driven Decision Making", "Structured Problem Solving"]),
    ("Driver Acquisition Funnel for a New-City Launch", "Marketplace Launch Challenges", "Managing inspection-partner capacity under a launch deadline",
     "Tell me about a time you worked under a tight deadline.", ["Execution", "Adaptability"]),
    ("Campus Rider Acquisition & Referral Program", "Referral Mechanism Design", "Designing a referral reward tied to the second ride",
     "How would you design a referral program?", ["Creativity", "Business Acumen"]),
    ("Campus Rider Acquisition & Referral Program", "Campus Growth Campaign", "Running a campus ambassador program at move-in week",
     "Tell me about a marketing campaign you ran.", ["Execution", "Stakeholder Management"]),
    ("Night-time Supply-Demand Balancing", "Supply-Demand Balancing", "Reallocating driver guarantees to late-night hours",
     "How would you fix long wait times on a marketplace?", ["Analytical Thinking", "Strategic Thinking"]),
    ("Checkout Fee Transparency Experiment", "Experimentation", "Designing the fee-transparency A/B test",
     "Walk me through an experiment you ran.", ["Data-Driven Decision Making", "Analytical Thinking"]),
    ("Checkout Fee Transparency Experiment", "Stakeholder Management", "Convincing finance that showing fees early wouldn't hurt take rate",
     "Tell me about a time you disagreed with a stakeholder.", ["Stakeholder Management", "Communication"]),
    ("Month-2 Churn Cohort Analysis", "Retention Analysis", "Finding that first-credit redemption predicts retention",
     "Tell me about an insight you found in data.", ["Analytical Thinking", "Data-Driven Decision Making"]),
]

KEY_NUMBERS = [
    ("Driver onboarding completion rate (before → after)", "31% → 52%", "%", "Driver Acquisition Funnel for a New-City Launch", "6 weeks, Mar–Apr 2024", "University City", "verified", "must_memorize"),
    ("Active drivers at launch", "320", "drivers", "Driver Acquisition Funnel for a New-City Launch", "May 2024", "University City", "verified", "must_memorize"),
    ("Cost per activated driver change", "−38%", "%", "Driver Acquisition Funnel for a New-City Launch", "Mar–Apr 2024", "University City", "verified", "useful"),
    ("Campus first-ride CPA (before → after)", "$18 → $11", "$", "Campus Rider Acquisition & Referral Program", "May–Sep 2024", "Campus", "verified", "must_memorize"),
    ("Referral rate among active riders", "9%", "%", "Campus Rider Acquisition & Referral Program", "Sep 2024", "Campus", "verified", "useful"),
    ("Late-night fill rate (pilot)", "64% → 78%", "%", "Night-time Supply-Demand Balancing", "Aug 2024", "University City", "requires_verification", "requires_verification"),
    ("Checkout conversion uplift", "+3.1 pp", "pp", "Checkout Fee Transparency Experiment", "2-week test, Sep 2023", "All markets", "verified", "must_memorize"),
    ("Month-2 churn ratio (no credit vs credit)", "~2x", "x", "Month-2 Churn Cohort Analysis", "Course dataset 2024", "n/a", "requires_verification", "useful"),
]

# ───────────────────────────── interviews (fictional transcripts) ─────────────────────────────
INTERVIEWS = [
    {"company_name": "Orbitly (fictional)", "position": "Growth Product Manager", "job_function": "Growth", "industry": "Travel",
     "stage": "Hiring Manager", "days_ago": 62, "language": "en",
     "transcript": """[00:00] Interviewer: Thanks for joining. Can you walk me through your resume briefly?
[00:10] Candidate: Sure. I studied business analytics and I've worked on growth and operations. Most recently I was on a launch team for a ride-hailing marketplace where I owned the driver acquisition funnel, and before that I was a product analyst intern on a food delivery checkout team.
[01:05] Interviewer: Tell me about a time you used data to make a decision.
[01:12] Candidate: We had a lot of driver sign ups but not many drivers finishing onboarding. We looked at the data and saw people dropping off, so we changed some things in the onboarding and it got better. The team was happy with the result.
[02:30] Interviewer: What exactly did you change, and how did you know it worked?
[02:36] Candidate: We added reminders and more inspection slots. The completion went up a lot.
[03:10] Interviewer: How would you improve activation for a travel booking app?
[03:18] Candidate: I would look at the funnel first. Then I would think about users, maybe new users don't know what to do, so I would add onboarding tips and maybe a discount.
[04:40] Interviewer: Why do you want to work at Orbitly?
[04:45] Candidate: I love travel and I think Orbitly is a great product with a lot of users, and I want to work on growth.
[05:30] Interviewer: Do you have any questions for me?
[05:33] Candidate: What does success look like in the first 90 days?"""},
    {"company_name": "Helix Commerce (fictional)", "position": "Marketing Manager, Performance", "job_function": "Marketing", "industry": "E-commerce",
     "stage": "First Round", "days_ago": 41, "language": "en",
     "transcript": """[00:00] Interviewer: Tell me about yourself.
[00:05] Candidate: I've worked across growth and marketing in marketplace businesses. At a ride-hailing startup I worked on rider acquisition on campus and a referral program, and earlier I did checkout analytics at a food delivery company.
[01:00] Interviewer: Describe a situation where you made a data-driven recommendation.
[01:08] Candidate: First, the situation: our paid social cost per first ride for campus riders was high and coupon users churned. My task was to bring CPA down without hurting retention. I analyzed CPA and four-week retention by channel and found coupon riders retained poorly. So we chose a give-get referral where credits unlock only after the referee's second ride, because that rewards the behavior we wanted. As a result, first-ride CPA dropped from 18 to 11 dollars and the referral rate reached 9 percent of active riders.
[03:20] Interviewer: How did you measure whether referral riders were incremental?
[03:26] Candidate: Honestly we didn't run a holdout, we compared against the coupon cohort. If I did it again I would run a geo holdout.
[04:10] Interviewer: How would you allocate a 100k budget across channels?
[04:16] Candidate: I'd start with marginal CPA per channel rather than average, test saturation by increasing spend in steps, and keep 10 to 15 percent for experiments. The goal is equal marginal CPA across channels subject to LTV.
[05:40] Interviewer: Tell me about a time you disagreed with a stakeholder.
[05:46] Candidate: There was a disagreement about discounts with the team. We talked about it and eventually agreed."""},
    {"company_name": "Tandem Mobility (fictional)", "position": "Strategy & Operations Associate", "job_function": "Strategy & Operations",
     "industry": "Ride-hailing", "stage": "Case Interview", "days_ago": 24, "language": "en",
     "transcript": """[00:00] Interviewer: Give an example of how analytics influenced your strategy.
[00:07] Candidate: At Northwind Rides I built an hourly supply-demand heatmap because weekend late nights had long wait times while afternoons had idle drivers. I proposed reallocating hourly guarantees from afternoons to late nights instead of adding budget. The city lead approved a two-week pilot and late-night fill rate improved from 64 to 78 percent.
[01:40] Interviewer: Why reallocate instead of increasing incentives?
[01:45] Candidate: Because demand was predictable and the afternoon guarantees were paying drivers to be idle, so the marginal value of a guarantee hour was much higher at night. Adding budget would have raised cost per trip.
[02:30] Interviewer: Our rides in one city dropped 10 percent week over week. How would you investigate?
[02:36] Candidate: First I'd check whether it's a data issue. Then segment by rider vs driver side, time of day, platform and new vs existing riders. Then check external factors like weather, holidays, competitor promos. Then I'd form hypotheses and validate with the data.
[04:00] Interviewer: Estimate the market size for e-scooter rides in a city of one million people.
[04:08] Candidate: I'd take the adult population, maybe 750k, assume 20 percent are potential users, they ride maybe 4 times a month, so 600k rides per month, at 3 dollars that's about 1.8 million dollars a month.
[05:20] Interviewer: Tell me about a time you failed.
[05:25] Candidate: I underestimated inspection partner capacity during the driver launch, so we had a backlog. I learned to plan capacity earlier."""},
    {"company_name": "Fernway Analytics (fictional)", "position": "Product Analyst", "job_function": "Data & Analytics", "industry": "SaaS",
     "stage": "Technical Screen", "days_ago": 9, "language": "en",
     "transcript": """[00:00] Interviewer: Tell me about a time you used data to make a decision.
[00:06] Candidate: At Larkspur Eats the final checkout step had the biggest abandonment. I analysed the funnel in SQL and sized the opportunity, then I wrote the analysis plan for an A/B test showing an all-in fee estimate on the cart page, with AOV and take rate as guardrails. After two weeks checkout conversion was up 3.1 percentage points and significant, with no significant AOV change, so we shipped it.
[02:00] Interviewer: How did you decide the sample size?
[02:05] Candidate: We used the baseline conversion, a minimum detectable effect of 2 points, 80 percent power and 5 percent significance, which gave us about two weeks of traffic.
[02:50] Interviewer: Walk me through an experiment you ran.
[02:55] Candidate: Same checkout experiment: the hypothesis was that price surprise causes abandonment. Control kept fees on the last step, treatment showed an estimate on the cart. Primary metric checkout conversion, guardrails AOV and take rate.
[04:00] Interviewer: How would you explain a statistically insignificant result to a PM?
[04:06] Candidate: I would say we can't conclude there is an effect, then show the confidence interval and whether the test had enough power, and suggest next steps."""},
]

JD_TEXT = """Growth Product Manager — Marketplace (Quillmart, fictional)

About the role
You will own the growth roadmap for our two-sided marketplace, from buyer acquisition to seller activation.

Responsibilities
- Own the acquisition and activation funnel for new buyers and sellers
- Design and run A/B tests and growth experiments to improve conversion
- Build referral and incentive programs that grow the marketplace efficiently
- Partner with marketing, data science and operations to balance supply and demand
- Define success metrics, dashboards and the north star metric for growth

Qualifications
- 2+ years in growth, product, or marketplace operations
- Strong SQL and experience analysing funnels and cohorts
- Experience with experimentation and statistical significance
- Ability to influence stakeholders without authority
- Understanding of unit economics (CAC, LTV, take rate)
"""

RESEARCH = [
    ("Ride-hailing", "Ride-hailing in mid-size university cities (demo research note)",
     {"market_size": "Demo estimate: ~$40M annual GMV in a 1M-population city", "market_growth": "Demo: 8–12% YoY",
      "customer_segments": "Students, commuters, night-life riders, airport travelers",
      "competitors": "Two national players + local taxi apps", "business_models": "Commission on fares; subscriptions for riders",
      "trends": "Driver supply constraints; EV incentives", "risks": "Regulation on driver classification",
      "strategic_implications": "Win on reliability (ETA) near dense demand nodes like campuses"},
     [("market_size", "Annual ride-hailing GMV in a 1M city ≈ $40M", "$40M", "estimated"),
      ("trends", "Late-night demand peaks Friday/Saturday 22:00–02:00", None, "hypothesis")], "2024-06"),
    ("Audiobooks", "Audiobook subscriptions — retention dynamics (demo research note)",
     {"market_growth": "Demo: double-digit growth 2019–2023", "consumer_behavior": "Listening concentrated in commutes and workouts",
      "revenue_models": "Credit-based subscription vs. all-you-can-listen", "risks": "Bundling by music streaming services",
      "strategic_implications": "First-title activation drives month-2 retention"},
     [("market_growth", "Audiobook market grew double digits 2019–2023", None, "historical")], "2023-11"),
]


def _set_created(db: Session, model, ids: list[str], when: datetime):
    if ids:
        db.query(model).filter(model.id.in_(ids)).update({"created_at": when}, synchronize_session=False)


def seed_demo(db: Session) -> dict:
    prev = config.runtime_overrides.get("ai_provider")
    config.runtime_overrides["ai_provider"] = "local"  # never call external APIs while seeding
    try:
        return _seed(db)
    finally:
        if prev is None:
            config.runtime_overrides.pop("ai_provider", None)
        else:
            config.runtime_overrides["ai_provider"] = prev


def _seed(db: Session) -> dict:
    indexing.ensure_fts()
    seed_reference(db)
    metrics = {m.name: m for m in db.query(Metric).filter_by(data_origin="real")}
    fws = {f.name: f for f in db.query(Framework).filter_by(data_origin="real")}
    industries = {i.name: i for i in db.query(Industry)}

    projects = {}
    for p in PROJECTS:
        obj = Project(**{k: v for k, v in p.items() if k != "key"}, data_origin=D, verification_status="verified")
        db.add(obj); db.flush()
        projects[p["key"]] = obj
        indexing.index_project(db, obj)

    cases = {}
    for i, c in enumerate(CASES, 1):
        data = {k: v for k, v in c.items() if k not in ("project", "metrics", "frameworks")}
        data["competencies"] = dumps(c["competencies"])
        data["job_functions"] = dumps(c["job_functions"])
        obj = Case(**data, project_id=projects[c["project"]].id, company_name=projects[c["project"]].company_name, code=f"D-{i:03d}",
                   data_origin=D, last_practiced_at=_dt(30 + i * 3))
        db.add(obj); db.flush()
        cases[c["title"]] = obj
        for mn in c["metrics"]:
            if mn in metrics:
                db.add(CaseMetric(case_id=obj.id, metric_id=metrics[mn].id, data_origin=D))
                db.add(Relation(src_type="case", src_id=obj.id, rel="uses_metric", dst_type="metric", dst_id=metrics[mn].id, data_origin=D))
        for fn in c["frameworks"]:
            if fn in fws:
                db.add(CaseFramework(case_id=obj.id, framework_id=fws[fn].id, data_origin=D))
                db.add(Relation(src_type="case", src_id=obj.id, rel="uses_framework", dst_type="framework", dst_id=fws[fn].id, data_origin=D))
        indexing.index_case(db, obj)

    for case_title, angle, title, q, comps in STORIES:
        c = cases[case_title]
        s = Story(case_id=c.id, project_id=c.project_id, title=title, angle=angle, context=c.business_context, problem=c.problem,
                  objective=c.objective, my_role=c.my_role, analysis=c.research or c.hypothesis, actions=c.execution, results=c.results,
                  competencies=dumps(comps), job_functions=c.job_functions, potential_questions=dumps([q]),
                  verification_status=c.verification_status, data_origin=D)
        db.add(s); db.flush()
        db.add(Relation(src_type="case", src_id=c.id, rel="contains_story", dst_type="story", dst_id=s.id, data_origin=D))
        indexing.index_story(db, s)

    for label, value, unit, case_title, period, geo, ver, memo in KEY_NUMBERS:
        c = cases[case_title]
        k = KeyNumber(label=label, value=value, unit=unit, case_id=c.id, project_id=c.project_id, period=period, geography=geo,
                      verification_status=ver, memo_status=memo, source=f"Demo source deck — {c.title}", data_origin=D,
                      memorized=memo == "useful")
        db.add(k); db.flush()
        db.add(Achievement(case_id=c.id, project_id=c.project_id, statement=label, value=value, unit=unit, period=period,
                           contribution_type=c.ownership_type, initiative_status="implemented" if ver == "verified" else "experimentally_validated",
                           verification_status=ver, data_origin=D, source_ref=dumps({"document": "Demo source deck"})))
        indexing.index_key_number(db, k)
    # Conflicting figures preserved side by side (README §6.5) — never auto-resolved.
    night = cases["Night-time Supply-Demand Balancing"]
    for v, src in (("78%", "Demo city dashboard export (Aug 2024)"), ("76%", "Demo pilot readout deck (Sep 2024)")):
        db.add(Achievement(case_id=night.id, project_id=night.project_id, statement="Late-night fill rate after pilot", value=v, unit="%",
                           period="Aug 2024", contribution_type="team", initiative_status="experimentally_validated",
                           verification_status="requires_verification", conflict_group="demo-fill-rate", source_ref=dumps({"document": src}), data_origin=D))

    # personal usage of frameworks (demo): mark via relation only — general frameworks stay 'ai_general'
    for title, rtype, ind, doc_fields, facts, pub in [(r[1], None, r[0], r[2], r[3], r[4]) for r in RESEARCH]:
        rd = ResearchDocument(industry_id=industries[ind].id if ind in industries else None, title=title, source="Demo research note",
                              publication_date=pub, data_origin=D, **doc_fields)
        db.add(rd); db.flush()
        for field, stmt, val, status in facts:
            db.add(ResearchFact(research_document_id=rd.id, industry_id=rd.industry_id, field=field, statement=stmt, value=val, status=status,
                                source="Demo research note", publication_date=pub, data_origin=D))
        indexing.index_research(db, rd)
    db.commit()

    # interviews: run the real pipeline (offline heuristics) and back-date records
    for spec in INTERVIEWS:
        iv = Interview(company_name=spec["company_name"], position=spec["position"], job_function=spec["job_function"], industry=spec["industry"],
                       stage=spec["stage"], interview_date=_d(spec["days_ago"]), language=spec["language"], data_origin=D,
                       notes="Demo interview (fictional).", outcome="pending")
        db.add(iv); db.flush()
        iv_svc.add_transcript(db, iv, spec["transcript"], None, "demo")
        db.commit()
        iv_svc.process_interview(db, iv)
        iv_svc.evaluate_interview(db, iv)
        when = _dt(spec["days_ago"])
        inst_ids = [i.id for i in db.query(InterviewQuestionInstance).filter_by(interview_id=iv.id)]
        ans_ids = [a.id for a in db.query(AnswerVersion).filter(AnswerVersion.instance_id.in_(inst_ids))]
        _set_created(db, AnswerVersion, ans_ids, when)
        db.query(LearningProgress).filter(LearningProgress.source_id.in_(ans_ids)).update({"recorded_at": when, "created_at": when}, synchronize_session=False)
        db.query(ImprovementPattern).filter(ImprovementPattern.source_id.in_(ans_ids)).update({"created_at": when}, synchronize_session=False)
        _set_created(db, Interview, [iv.id], when)
        db.commit()

    # practice history: two attempts on the weakest question, showing improvement
    from ..models import Question
    q = db.query(Question).filter_by(data_origin=D).filter(Question.text.ilike("%used data to make a decision%")).first()
    attempts = [
        (20, "We had low driver onboarding completion. I looked at the data and changed the onboarding, and completion improved."),
        (12, "At Northwind Rides I owned the driver acquisition funnel before a new-city launch. Sign-ups were fine but only 31% finished "
             "onboarding, so I called 40 drop-off applicants and found the inspection appointment was the bottleneck. Because buying more "
             "applications wouldn't fix that step, I chose to add weekend inspection slots and an SMS reminder sequence, which I A/B tested, "
             "instead of raising the sign-up bonus. As a result completion rose from 31% to 52% in six weeks, we launched with 320 active "
             "drivers, and cost per activated driver fell 38%. The lesson: talk to drop-offs before buying more traffic."),
        (4, "First, the decision: I moved our driver budget from buying more sign-ups to fixing onboarding. The data showed only 31% of applicants "
            "completed onboarding, and 40 calls with drop-offs showed the inspection appointment was the bottleneck. I owned the funnel, so I "
            "proposed weekend inspection slots and tested SMS reminders, rejecting a bigger sign-up bonus because it raises cost for every "
            "driver. Result: completion went from 31% to 52% in six weeks, 320 active drivers at launch, and 38% lower cost per activated driver."),
    ]
    if q:
        for days_ago, text_ in attempts:
            s = practice.start_session(db, mode="weakness", socratic=False, origin=D, question_id=q.id)
            practice.take_turn(db, s, text_, "answer")
            s.status = "completed"
            when = _dt(days_ago)
            att = db.query(PracticeAttempt).filter_by(session_id=s.id).all()
            ids = [a.id for a in att]
            _set_created(db, PracticeAttempt, ids, when)
            _set_created(db, type(s), [s.id], when)
            db.query(AnswerVersion).filter(AnswerVersion.attempt_id.in_(ids)).update({"created_at": when}, synchronize_session=False)
            db.query(LearningProgress).filter(LearningProgress.source_id.in_(ids)).update({"recorded_at": when, "created_at": when}, synchronize_session=False)
            db.query(ImprovementPattern).filter(ImprovementPattern.source_id.in_(ids)).update({"created_at": when}, synchronize_session=False)
            db.query(ReviewSchedule).filter_by(item_id=q.id).update({"next_review": when + timedelta(days=2)}, synchronize_session=False)
            db.commit()
    # one case recall + metric recall
    c = cases["Checkout Fee Transparency Experiment"]
    s = practice.start_session(db, mode="case_recall", socratic=False, origin=D, case_id=c.id)
    practice.take_turn(db, s, "Larkspur Eats checkout: fees were shown only at the last step, causing abandonment. I analysed the funnel in SQL and "
                              "planned an A/B test showing a fee estimate on the cart page; conversion +3.1 pp, AOV unchanged.", "answer")
    db.commit()

    jd = JobDescription(company="Quillmart (fictional)", position="Growth Product Manager — Marketplace", raw_text=JD_TEXT,
                        interview_date=TODAY + timedelta(days=6), data_origin=D)
    db.add(jd); db.commit()
    prep.analyze_jd(db, jd)
    prep.build_pack(db, jd)
    db.commit()
    stats = {t: db.execute(text(f"SELECT COUNT(*) FROM {t} WHERE data_origin='demo'")).scalar()
             for t in ("interviews", "questions", "cases", "stories", "key_numbers", "practice_attempts", "preparation_packs")}
    return stats
