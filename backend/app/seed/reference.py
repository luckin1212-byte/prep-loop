"""General professional reference library (metrics, frameworks, industries).

These are GENERAL definitions — not personal claims — so they are seeded once as
data_origin='real' with knowledge_type='general_definition' / usage_type='ai_general'.
They therefore survive demo reset/delete. Personal usage is recorded separately
(case_metrics, key_numbers, frameworks.usage_type='personally_used' after review).
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from ..db import dumps
from ..models import Competency, Framework, Industry, Metric
from ..taxonomy import COMPETENCIES, INDUSTRIES

# name, abbr, category, definition, formula, numerator, denominator, unit, meaning, when_to_use, factors, misinterpretation, related
M = [
    # Marketing
    ("Cost per Acquisition", "CPA", "Marketing", "Average paid media cost to obtain one conversion (e.g. signup, first order).",
     "Spend / Conversions", "Media spend", "Conversions", "$", "Efficiency of paid acquisition for a defined conversion event.",
     "Comparing channels/campaigns on cost to drive a specific action.", "Bid strategy, targeting, creative, CVR, attribution window.",
     "CPA depends on the conversion definition — a 'signup' CPA is not comparable to a 'first order' CPA.", ["CAC", "CVR", "ROAS"]),
    ("Customer Acquisition Cost", "CAC", "Marketing", "Fully loaded cost to acquire one paying customer.",
     "(Marketing + Sales costs) / New paying customers", "Total acquisition costs", "New paying customers", "$",
     "Unit cost of growth; compared against LTV.", "Unit economics, payback, budget planning.",
     "Channel mix, organic share, incentives, sales cycle.", "Blended CAC hides expensive paid channels behind organic growth.",
     ["LTV", "CAC Payback Period", "CPA"]),
    ("Cost per Click", "CPC", "Marketing", "Average cost paid per ad click.", "Spend / Clicks", "Spend", "Clicks", "$",
     "Traffic cost.", "Search/social bidding optimization.", "Auction competition, quality score, CTR.",
     "Low CPC is meaningless if CVR is poor.", ["CTR", "CPM", "CVR"]),
    ("Cost per Mille", "CPM", "Marketing", "Cost per 1,000 ad impressions.", "Spend / Impressions × 1000", "Spend", "Impressions / 1000", "$",
     "Price of reach.", "Awareness campaigns, inventory comparison.", "Audience scarcity, seasonality, placement.",
     "Cheap CPM may mean low-quality inventory.", ["Reach", "Frequency", "CTR"]),
    ("Click-Through Rate", "CTR", "Marketing", "Share of impressions that resulted in a click.", "Clicks / Impressions", "Clicks", "Impressions", "%",
     "Creative and targeting relevance.", "Creative testing.", "Creative, placement, audience fit.",
     "High CTR with low CVR signals misleading creative or poor landing page.", ["CPC", "CVR"]),
    ("Conversion Rate", "CVR", "Marketing", "Share of visitors/clicks that complete the target action.", "Conversions / Visitors (or Clicks)",
     "Conversions", "Visitors or clicks", "%", "Funnel efficiency.", "Landing page, funnel step analysis.",
     "Traffic quality, UX, price, trust.", "Always specify the denominator (sessions vs. users vs. clicks).", ["CTR", "CPA"]),
    ("Return on Ad Spend", "ROAS", "Marketing", "Revenue attributed to ads per $1 of ad spend.", "Attributed revenue / Ad spend",
     "Attributed revenue", "Ad spend", "x", "Revenue efficiency of paid media.", "E-commerce performance marketing.",
     "Attribution model, AOV, CVR.", "ROAS ignores margin — a 3x ROAS can still lose money.", ["ROI", "CPA", "Attribution"]),
    ("Return on Investment", "ROI", "Marketing", "Net profit generated relative to cost.", "(Gain − Cost) / Cost", "Gain − Cost", "Cost", "%",
     "Profitability of an investment.", "Budget justification.", "Margin, time horizon, incrementality.",
     "Often confused with ROAS; ROI should use profit, not revenue.", ["ROAS", "LTV"]),
    ("Reach", None, "Marketing", "Number of unique people exposed to a message.", "Unique users exposed", None, None, "people",
     "Breadth of awareness.", "Brand campaigns.", "Budget, targeting breadth.", "Reach ≠ impressions.", ["Impressions", "Frequency"]),
    ("Impressions", None, "Marketing", "Total number of times an ad/content was displayed.", "Count of displays", None, None, "count",
     "Volume of exposure.", "Media delivery checks.", "Budget, CPM.", "Includes repeat views of the same user.", ["Reach", "CPM"]),
    ("Frequency", None, "Marketing", "Average number of exposures per reached user.", "Impressions / Reach", "Impressions", "Reach", "x",
     "Message repetition.", "Diagnosing ad fatigue.", "Audience size, budget.", "Too-high frequency drives fatigue and rising CPA.", ["Reach"]),
    ("Organic Traffic", None, "Marketing", "Visits from unpaid sources (search, direct, referral).", "Count of unpaid sessions", None, None,
     "sessions", "Brand pull and SEO strength.", "SEO / content strategy.", "Rankings, brand awareness.",
     "Paid campaigns can inflate 'organic' via brand search halo.", ["CAC"]),
    ("Attribution", None, "Marketing", "Method of assigning conversion credit to touchpoints.", "Model-dependent (last-click, linear, data-driven)",
     None, None, "model", "Determines which channel gets credit.", "Channel budget allocation.", "Window length, model choice, tracking loss.",
     "Last-click over-credits bottom-funnel channels.", ["ROAS", "CPA"]),
    ("Cost per Lead", "CPL", "Marketing", "Cost to generate one lead.", "Spend / Leads", "Spend", "Leads", "$", "Lead-gen efficiency.",
     "B2B demand generation.", "Form friction, targeting.", "Cheap leads may never convert to SQLs.", ["MQL", "Lead Conversion"]),
    # Growth
    ("Activation Rate", None, "Growth", "Share of new users who reach the first moment of value.", "Activated users / New users",
     "Users reaching the 'aha' event", "New users", "%", "Onboarding effectiveness.", "Onboarding experiments.",
     "Time to value, friction, incentives.", "Definition of 'activated' must predict retention.", ["Retention", "Time to Value"]),
    ("Retention Rate", None, "Growth", "Share of a cohort still active after N periods.", "Active users at N / Cohort size",
     "Users active in period N", "Users in starting cohort", "%", "Product-market fit and habit.", "Cohort analysis.",
     "Value delivery, competition, seasonality.", "Blended retention mixes cohorts of different quality.", ["Churn", "Cohort Retention"]),
    ("Churn Rate", None, "Growth", "Share of customers lost in a period.", "Customers lost / Customers at start", "Customers lost",
     "Customers at start of period", "%", "Leakage of the customer base.", "Subscription businesses.", "Price, value, involuntary churn.",
     "Monthly vs annual churn are not linearly convertible.", ["Retention Rate", "LTV"]),
    ("Referral Rate", None, "Growth", "Share of users who refer at least one new user.", "Referring users / Active users", "Referring users",
     "Active users", "%", "Word-of-mouth strength.", "Referral program evaluation.", "Incentive design, shareability.",
     "Incentivized referrals may be low-quality.", ["Viral Coefficient"]),
    ("Viral Coefficient", "K-factor", "Growth", "New users generated by each existing user.", "Invites per user × Invite conversion rate",
     "Invites × conversion", "Users", "x", "Self-sustaining growth when > 1.", "Growth loop design.", "Invite UX, incentives.",
     "Ignores cycle time — speed of the loop matters.", ["Referral Rate"]),
    ("Customer Lifetime Value", "LTV", "Growth", "Expected gross profit from a customer over their lifetime.",
     "ARPU × Gross margin / Churn rate", "ARPU × margin", "Churn rate", "$", "Ceiling for acquisition spend.",
     "Unit economics, LTV/CAC.", "Retention, pricing, margin.", "Using revenue instead of gross profit overstates LTV.", ["CAC", "Churn Rate"]),
    ("CAC Payback Period", None, "Growth", "Months for gross profit to recover CAC.", "CAC / (Monthly ARPU × Gross margin)", "CAC",
     "Monthly gross profit per customer", "months", "Capital efficiency.", "Cash planning.", "CAC, margin, ARPU.",
     "Ignores churn before payback.", ["CAC", "LTV"]),
    ("Cohort Retention", None, "Growth", "Retention curve for users grouped by start period.", "Active in period N / Cohort size, per cohort",
     None, None, "%", "Shows whether newer cohorts retain better.", "Evaluating product changes over time.", "Acquisition mix, product changes.",
     "Small cohorts are noisy.", ["Retention Rate"]),
    ("Repeat Purchase Rate", None, "Growth", "Share of customers who purchase more than once in a period.", "Repeat buyers / Total buyers",
     "Customers with ≥2 orders", "All customers", "%", "Habit and satisfaction.", "E-commerce / delivery.", "Assortment, delivery experience.",
     "Window length changes the number dramatically.", ["Retention Rate", "AOV"]),
    # Product
    ("Daily Active Users", "DAU", "Product", "Unique users active in a day.", "Count of unique active users per day", None, None, "users",
     "Engagement scale.", "Daily-use products.", "Seasonality, notifications.", "'Active' must be meaningfully defined.", ["MAU", "Stickiness"]),
    ("Weekly Active Users", "WAU", "Product", "Unique users active in a week.", "Unique active users per 7 days", None, None, "users",
     "Engagement for weekly-use products.", "B2B / weekly cadence.", "Usage cadence.", "", ["DAU", "MAU"]),
    ("Monthly Active Users", "MAU", "Product", "Unique users active in 30 days.", "Unique active users per 30 days", None, None, "users",
     "Size of engaged base.", "Reporting reach.", "Acquisition, retention.", "Can grow while engagement falls.", ["DAU", "Stickiness"]),
    ("Stickiness", None, "Product", "How often monthly users come back daily.", "DAU / MAU", "DAU", "MAU", "%", "Habit strength.",
     "Comparing engagement across products.", "Use case frequency.", "Low stickiness is fine for infrequent-use products.", ["DAU", "MAU"]),
    ("Feature Adoption Rate", None, "Product", "Share of eligible users who use a feature.", "Feature users / Eligible users", "Feature users",
     "Eligible active users", "%", "Feature value and discoverability.", "Post-launch evaluation.", "Discoverability, relevance.",
     "Use eligible users as denominator, not all users.", ["Engagement"]),
    ("Task Completion Rate", None, "Product", "Share of started tasks that are completed.", "Completed tasks / Started tasks",
     "Completed", "Started", "%", "Usability.", "UX research, flow optimization.", "Friction, errors.", "", ["Error Rate"]),
    ("Time to Value", "TTV", "Product", "Time from signup to first value moment.", "Median(time of first value event − signup)", None, None,
     "time", "Onboarding speed.", "Activation work.", "Setup steps, data import.", "Use median, not mean.", ["Activation Rate"]),
    ("Engagement", None, "Product", "Depth/frequency of usage (sessions, actions, time).", "Defined per product", None, None, "varies",
     "Value delivered.", "Product health.", "Content, features.", "Time spent can rise because UX got worse.", ["DAU"]),
    ("Net Promoter Score", "NPS", "Product", "Likelihood to recommend (0–10).", "% Promoters (9–10) − % Detractors (0–6)", None, None, "score",
     "Loyalty sentiment.", "Relationship tracking.", "Experience, expectations.", "Not a growth metric by itself; small samples are noisy.", ["CSAT"]),
    ("Customer Satisfaction", "CSAT", "Product", "Satisfaction with a specific interaction.", "Satisfied responses / Total responses",
     "4–5 ratings", "All ratings", "%", "Transactional quality.", "Support, delivery experience.", "Service quality.", "Response bias.", ["NPS"]),
    ("Error Rate", None, "Product", "Share of requests/actions that fail.", "Errors / Total requests", "Errors", "Requests", "%",
     "Reliability.", "Quality monitoring.", "Releases, load.", "", ["Task Completion Rate"]),
    # Marketplace
    ("Gross Merchandise Value", "GMV", "Marketplace", "Total value of transactions through the platform.", "Σ order value",
     None, None, "$", "Marketplace scale.", "Top-line health.", "Orders × AOV.", "GMV ≠ revenue; refunds and subsidies matter.", ["Take Rate", "Orders", "Average Order Value"]),
    ("Orders", None, "Marketplace", "Count of completed transactions.", "Count", None, None, "count", "Demand volume.", "Daily ops.",
     "Demand, supply availability.", "", ["GMV"]),
    ("Take Rate", None, "Marketplace", "Platform revenue as share of GMV.", "Net revenue / GMV", "Net revenue", "GMV", "%",
     "Monetization.", "Pricing strategy.", "Commission, fees, incentives.", "Incentives can make effective take rate negative.", ["GMV"]),
    ("Fill Rate", None, "Marketplace", "Share of requests fulfilled.", "Fulfilled requests / Total requests", "Fulfilled", "Requests", "%",
     "Supply sufficiency.", "Supply-demand balancing.", "Supply hours, dispatch.", "", ["Match Rate", "Marketplace Liquidity"]),
    ("Match Rate", None, "Marketplace", "Share of requests matched with a provider.", "Matched requests / Requests", "Matched", "Requests", "%",
     "Liquidity.", "Ride-hailing / delivery dispatch.", "Density, ETA radius.", "Matched ≠ completed (cancellations).", ["Fill Rate", "Completion Rate"]),
    ("Supply Utilization", None, "Marketplace", "Share of supply time spent on paid work.", "Busy hours / Online hours", "Busy hours",
     "Online hours", "%", "Supply-side earnings and efficiency.", "Driver incentives.", "Demand density.",
     "Very high utilization means riders wait longer.", ["Supply-Demand Balance"]),
    ("Driver Cancellation Rate", None, "Marketplace", "Share of accepted trips cancelled by drivers.", "Driver cancels / Accepted trips",
     "Driver cancels", "Accepted trips", "%", "Supply reliability.", "Ride-hailing quality.", "Pickup distance, fare.", "", ["Completion Rate"]),
    ("Completion Rate", None, "Marketplace", "Share of requests that end in a completed trip/order.", "Completed / Requests", "Completed",
     "Requests", "%", "End-to-end reliability.", "Marketplace health.", "Match, cancels.", "", ["Match Rate"]),
    ("Average Order Value", "AOV", "Marketplace", "Average value per order.", "GMV / Orders", "GMV", "Orders", "$", "Basket size.",
     "Pricing, bundling.", "Mix, promotions.", "Promotions can lift orders but drop AOV.", ["GMV"]),
    ("Marketplace Liquidity", None, "Marketplace", "Probability a listing/request transacts within a time window.",
     "Transacted within T / Total", None, None, "%", "Core marketplace health.", "Launch readiness.", "Density, pricing.", "", ["Fill Rate"]),
    ("Supply-Demand Balance", None, "Marketplace", "Ratio of available supply to demand at a place/time.", "Available supply / Requests",
     "Supply", "Demand", "ratio", "Wait times and earnings.", "Surge pricing, incentives.", "Time of day, events.", "", ["Supply Utilization"]),
    # Sales
    ("Marketing Qualified Lead", "MQL", "Sales", "Lead that meets marketing's fit/engagement criteria.", "Count", None, None, "count",
     "Pipeline input.", "Lead scoring.", "Scoring model.", "", ["SQL", "Lead Conversion"]),
    ("Sales Qualified Lead", "SQL", "Sales", "Lead accepted by sales as a real opportunity candidate.", "Count", None, None, "count",
     "Pipeline quality.", "Marketing-sales handoff.", "Qualification framework.", "", ["MQL", "Opportunity Conversion"]),
    ("Lead Conversion Rate", None, "Sales", "Share of leads that become opportunities or customers.", "Converted leads / Leads",
     "Converted", "Leads", "%", "Funnel efficiency.", "Funnel diagnostics.", "Lead quality, speed to lead.", "", ["MQL", "SQL"]),
    ("Opportunity Conversion", None, "Sales", "Share of opportunities that progress to the next stage.", "Next-stage opps / Opps", None, None,
     "%", "Stage health.", "Pipeline reviews.", "", "", ["Win Rate"]),
    ("Win Rate", None, "Sales", "Share of closed opportunities that are won.", "Won / (Won + Lost)", "Won", "Closed opportunities", "%",
     "Sales effectiveness.", "Forecasting.", "Fit, competition, pricing.", "Excluding stalled deals inflates win rate.", ["Pipeline Value"]),
    ("Pipeline Value", None, "Sales", "Total value of open opportunities.", "Σ opportunity amount", None, None, "$", "Future revenue potential.",
     "Coverage planning.", "", "Unweighted pipeline overstates expected revenue.", ["Win Rate", "Forecast Accuracy"]),
    ("Average Deal Size", None, "Sales", "Average value of won deals.", "Won revenue / Won deals", "Won revenue", "Won deals", "$", "", "", "", "",
     ["Revenue"]),
    ("Sales Cycle Length", None, "Sales", "Average time from opportunity creation to close.", "Mean(close date − create date)", None, None, "days",
     "Velocity.", "Capacity planning.", "Deal size, stakeholders.", "", ["Win Rate"]),
    ("Revenue", None, "Sales", "Income recognized from sales.", "Σ recognized sales", None, None, "$", "", "", "", "", ["Average Deal Size"]),
    ("Quota Attainment", None, "Sales", "Share of quota achieved.", "Closed revenue / Quota", "Closed revenue", "Quota", "%", "", "", "", "", ["Revenue"]),
    ("Forecast Accuracy", None, "Sales", "How close forecast was to actual.", "1 − |Actual − Forecast| / Actual", None, None, "%", "", "", "", "",
     ["Pipeline Value"]),
]

# name, kind, category, definition, purpose, when_to_use, steps, example, mistakes, limitations, related_metrics
F = [
    ("STP", "Marketing", "Segmentation, Targeting, Positioning.", "Choose who to serve and how to win them.",
     "Go-to-market and campaign strategy.", ["Segment the market on needs/behaviors", "Evaluate segment attractiveness", "Target 1–2 segments",
                                             "Craft positioning vs. alternatives"], "Students vs. commuters for a ride-hailing launch.",
     "Segmenting on demographics only.", "Static; doesn't size channels.", ["CAC", "CVR"]),
    ("4Ps", "Marketing", "Product, Price, Place, Promotion.", "Check the marketing mix is coherent.", "Launch planning.",
     ["Product", "Price", "Place (distribution)", "Promotion"], "", "Treating it as a checklist without trade-offs.", "Product-centric; misses experience.", []),
    ("AARRR", "Growth", "Acquisition, Activation, Retention, Referral, Revenue (pirate metrics).", "Diagnose the growth funnel.",
     "Finding the weakest funnel stage.", ["Define each stage event", "Measure conversion between stages", "Find the biggest leak", "Prioritize experiments"],
     "", "Optimizing acquisition while retention is broken.", "Linear view of non-linear loops.", ["Activation Rate", "Retention Rate", "Referral Rate"]),
    ("Marketing Funnel", "Marketing", "Awareness → Consideration → Conversion → Loyalty.", "Map messaging and metrics to stages.", "Campaign planning.",
     ["Map stages", "Assign KPIs per stage", "Diagnose drop-offs"], "", "", "", ["CTR", "CVR"]),
    ("Attribution Modeling", "Marketing", "Assigning conversion credit across touchpoints.", "Allocate budget correctly.", "Multi-channel spend.",
     ["Choose model", "Set window", "Compare models", "Validate with incrementality tests"], "", "Trusting last-click blindly.", "Tracking loss.", ["ROAS"]),
    ("Cohort Analysis", "Strategy & Analytics", "Comparing groups by start period over time.", "Separate mix effects from real change.",
     "Retention and LTV analysis.", ["Define cohort", "Define activity", "Build retention matrix", "Compare curves"], "", "Too-small cohorts.", "", ["Cohort Retention"]),
    ("Customer Segmentation", "Marketing", "Grouping customers by shared needs/behaviors.", "Tailor product and messaging.", "",
     ["Choose variables", "Cluster", "Profile segments", "Act"], "", "", "", []),
    ("Campaign ROI", "Marketing", "Profit return of a campaign.", "Justify spend.", "Post-campaign review.", ["Measure incremental revenue", "Subtract costs", "Divide by cost"],
     "", "Counting non-incremental revenue.", "", ["ROI", "ROAS"]),
    ("Channel Optimization", "Marketing", "Reallocating budget by marginal efficiency.", "Lower blended CAC.", "",
     ["Compute marginal CPA per channel", "Shift budget to lowest marginal CPA", "Re-test saturation"], "", "Using average not marginal CPA.", "", ["CPA", "CAC"]),
    ("User Journey Mapping", "Product", "Visualizing steps, emotions and pain points of a user achieving a goal.", "Find friction.", "Discovery.",
     ["Pick persona & goal", "List stages", "Capture actions/thoughts/emotions", "Mark pain points", "Prioritize opportunities"], "", "", "", []),
    ("User Flow", "Product", "Screen-level path to complete a task.", "Design and debug UX.", "", ["Entry point", "Steps", "Decisions", "Exit"], "", "", "", ["Task Completion Rate"]),
    ("Workflow Analysis", "Product", "Breaking a process into steps, roles and handoffs.", "Remove waste.", "", ["Map current state", "Measure steps", "Find bottlenecks", "Design future state"], "", "", "", []),
    ("PRD", "Product", "Product Requirements Document.", "Align teams on problem, scope, requirements, success metrics.", "Before build.",
     ["Problem & goals", "Users & use cases", "Requirements", "Success metrics", "Risks & open questions"], "", "Specifying solutions without the problem.", "", []),
    ("Product Discovery", "Product", "Validating value, usability, feasibility, viability before building.", "", "", ["Opportunity", "Assumptions", "Experiments", "Decide"], "", "", "", []),
    ("RICE", "Product", "Reach × Impact × Confidence / Effort.", "Prioritize features.", "Roadmap prioritization.",
     ["Estimate Reach", "Score Impact", "Assign Confidence", "Estimate Effort", "Rank by score"], "", "False precision.", "Ignores strategic fit.", []),
    ("ICE", "Product", "Impact × Confidence × Ease.", "Fast experiment prioritization.", "Growth backlogs.", ["Score Impact", "Score Confidence", "Score Ease", "Rank"], "", "", "", []),
    ("North Star Metric", "Product", "Single metric capturing the core value delivered to users.", "Align teams.", "Strategy.",
     ["Define value moment", "Choose metric", "Break into input metrics"], "", "Choosing revenue as the NSM.", "", []),
    ("Product Roadmap", "Product", "Time-sequenced plan of outcomes/initiatives.", "", "", ["Themes", "Outcomes", "Initiatives", "Sequencing"], "", "", "", []),
    ("Experiment Design", "Product", "Designing a controlled test to estimate causal impact.", "", "", ["Hypothesis", "Metric & guardrails", "Sample size", "Randomization", "Analysis plan"], "", "Peeking.", "", []),
    ("Growth Loops", "Growth", "Self-reinforcing cycles where output feeds input.", "Compounding growth.", "", ["Identify input", "Action", "Output that re-feeds input", "Measure cycle time"], "", "", "", ["Viral Coefficient"]),
    ("Acquisition-Activation-Retention", "Growth", "Three-stage growth diagnosis.", "", "", ["Acquire", "Activate", "Retain"], "", "", "", ["Activation Rate"]),
    ("Referral Loops", "Growth", "Users bringing users via incentives/sharing.", "", "", ["Trigger", "Share", "Convert", "Reward"], "", "", "", ["Referral Rate"]),
    ("Incentive Design", "Growth", "Designing rewards to change behavior economically.", "", "", ["Target behavior", "Reward type", "Eligibility", "Cost cap", "Fraud controls"], "", "Ignoring fraud and subsidy dependence.", "", []),
    ("Lifecycle Marketing", "Growth", "Messaging tied to user lifecycle stage.", "", "", ["Stages", "Triggers", "Messages", "Measure"], "", "", "", []),
    ("Funnel Optimization", "Growth", "Systematically improving stage conversion.", "", "", ["Instrument funnel", "Find biggest drop", "Hypothesize", "Test"], "", "", "", ["CVR"]),
    ("Growth Experimentation", "Growth", "Rapid hypothesis→test→learn loop.", "", "", ["Backlog", "Prioritize (ICE)", "Test", "Learn"], "", "", "", []),
    ("BANT", "Sales", "Budget, Authority, Need, Timing.", "Qualify leads.", "", ["Budget", "Authority", "Need", "Timing"], "", "", "", ["SQL"]),
    ("MEDDIC", "Sales", "Metrics, Economic buyer, Decision criteria, Decision process, Identify pain, Champion.", "Qualify complex deals.", "", ["M", "E", "D", "D", "I", "C"], "", "", "", ["Win Rate"]),
    ("SPIN Selling", "Sales", "Situation, Problem, Implication, Need-payoff questions.", "Discovery calls.", "", ["Situation", "Problem", "Implication", "Need-payoff"], "", "", "", []),
    ("Pipeline Management", "Sales", "Managing opportunities through stages.", "", "", ["Stage definitions", "Coverage", "Hygiene", "Forecast"], "", "", "", ["Pipeline Value"]),
    ("Lead Qualification", "Sales", "Determining if a lead fits.", "", "", ["Fit", "Intent", "Timing"], "", "", "", ["MQL"]),
    ("Objection Handling", "Sales", "Addressing buyer concerns.", "", "", ["Listen", "Acknowledge", "Explore", "Respond", "Confirm"], "", "", "", []),
    ("SWOT", "Strategy & Analytics", "Strengths, Weaknesses, Opportunities, Threats.", "Situation assessment.", "", ["S", "W", "O", "T", "So-what"], "", "Listing without implications.", "", []),
    ("Porter's Five Forces", "Strategy & Analytics", "Industry attractiveness via five competitive forces.", "", "Market entry.", ["Rivalry", "New entrants", "Substitutes", "Buyer power", "Supplier power"], "", "", "", []),
    ("TAM / SAM / SOM", "Strategy & Analytics", "Total, serviceable, obtainable market sizing.", "", "Market sizing.", ["TAM", "SAM", "SOM", "Sanity check"], "", "Top-down only.", "", []),
    ("Unit Economics", "Strategy & Analytics", "Revenue and cost per unit (order, customer).", "", "", ["Define unit", "Revenue per unit", "Variable costs", "Contribution margin"], "", "", "", ["LTV", "CAC"]),
    ("Root Cause Analysis", "Strategy & Analytics", "Finding the underlying cause of a metric change.", "", "Metric drop questions.",
     ["Clarify metric & timeframe", "Check data issues", "Segment (platform, geo, cohort)", "Internal vs external factors", "Hypothesize & validate"], "", "Jumping to a cause.", "", []),
    ("Hypothesis Testing", "Strategy & Analytics", "Statistical test of a claim.", "", "", ["H0/H1", "Test choice", "Significance", "Decision"], "", "", "", []),
    ("Regression", "Strategy & Analytics", "Modeling relationships between variables.", "", "", ["Specify", "Fit", "Diagnose", "Interpret"], "", "Causal claims from correlation.", "", []),
    ("A/B Testing", "Strategy & Analytics", "Randomized controlled experiment of two variants.", "", "", ["Hypothesis", "Metric", "Sample size", "Run", "Analyze"], "", "Peeking, novelty effects.", "", []),
    ("MECE", "Strategy & Analytics", "Mutually Exclusive, Collectively Exhaustive.", "Clean structuring.", "Any case answer.", ["List buckets", "Check overlaps", "Check gaps"], "", "", "", []),
    ("Issue Trees", "Strategy & Analytics", "Hierarchical decomposition of a problem.", "", "Case interviews.", ["Key question", "Branches (MECE)", "Hypotheses", "Analyses"], "", "", "", []),
    ("STAR", "Behavioral", "Situation, Task, Action, Result.", "Structure behavioral answers.", "Behavioral questions.", ["Situation", "Task", "Action", "Result", "(Learning)"], "", "Spending too long on Situation.", "", []),
]


def seed_reference(db: Session) -> dict:
    created = {"metrics": 0, "frameworks": 0, "industries": 0, "competencies": 0}
    have = {m.name for m in db.query(Metric).filter_by(data_origin="real").all()}
    for (name, abbr, cat, d, f, num, den, unit, meaning, when, factors, mis, rel) in M:
        if name in have:
            continue
        db.add(Metric(name=name, abbreviation=abbr, category=cat, definition=d, formula=f, numerator=num, denominator=den, unit=unit,
                      business_meaning=meaning, when_to_use=when, factors=factors, misinterpretations=mis, related_metrics=dumps(rel),
                      knowledge_type="general_definition", verification_status="general_knowledge", source="General industry definition",
                      data_origin="real"))
        created["metrics"] += 1
    have = {f.name for f in db.query(Framework).filter_by(data_origin="real").all()}
    for (name, cat, d, purpose, when, steps, ex, mistakes, lim, rel) in F:
        if name in have:
            continue
        db.add(Framework(name=name, category=cat, definition=d, purpose=purpose, when_to_use=when, steps=dumps(steps), example=ex or None,
                         common_mistakes=mistakes or None, limitations=lim or None, related_metrics=dumps(rel), usage_type="ai_general",
                         kind="methodology" if cat == "Strategy & Analytics" and name in ("Regression", "Hypothesis Testing", "A/B Testing") else "framework",
                         source="General professional knowledge", data_origin="real"))
        created["frameworks"] += 1
    have = {i.name for i in db.query(Industry).all()}
    for name in INDUSTRIES:
        if name not in have:
            db.add(Industry(name=name, data_origin="real"))
            created["industries"] += 1
    have = {c.name for c in db.query(Competency).all()}
    for c in COMPETENCIES:
        if c not in have:
            db.add(Competency(name=c, data_origin="real"))
            created["competencies"] += 1
    db.commit()
    if created["metrics"] or created["frameworks"]:
        from ..services import indexing
        indexing.ensure_fts()
        for m in db.query(Metric).filter_by(data_origin="real", knowledge_type="general_definition"):
            indexing.index_metric(db, m)
        for f in db.query(Framework).filter_by(data_origin="real", usage_type="ai_general"):
            indexing.index_framework(db, f)
        db.commit()
    return created
