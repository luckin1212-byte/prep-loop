"""Controlled vocabularies used across the app (README §4.1, §5, §6.1, §13)."""

JOB_FUNCTIONS = [
    "Product Management", "Marketing", "Growth", "Sales", "Strategy & Operations",
    "Data & Analytics", "General Behavioral", "Other",
]

QUESTION_CATEGORIES: dict[str, list[str]] = {
    "General": ["Self Introduction", "Career Goals", "Why This Company", "Why This Role", "Career Motivation",
                "Strengths and Weaknesses", "Closing Questions"],
    "Behavioral": ["Leadership", "Teamwork", "Conflict Resolution", "Failure and Learning", "Adaptability",
                   "Ownership", "Stakeholder Management", "Communication"],
    "Product Management": ["Product Sense", "Product Design", "User Journey", "Feature Prioritization",
                           "Product Strategy", "Product Analytics", "Roadmap", "Experimentation", "User Research",
                           "Product Improvement"],
    "Marketing": ["Marketing Strategy", "Campaign Planning", "Customer Segmentation", "Brand Strategy",
                  "Performance Marketing", "Channel Optimization", "Marketing Analytics", "Attribution", "ROI Analysis"],
    "Growth": ["User Acquisition", "Activation", "Retention", "Referral", "Growth Loops", "Funnel Optimization",
               "Marketplace Growth", "Incentive Design", "Experimentation"],
    "Sales & Business Development": ["Lead Generation", "Account Management", "Pipeline Management",
                                     "Sales Conversion", "Negotiation", "Objection Handling", "Revenue Growth",
                                     "Client Relationship Management"],
    "Strategy & Operations": ["Market Entry", "Market Sizing", "Competitive Analysis", "Operational Efficiency",
                              "Business Model", "Supply-Demand Analysis", "Unit Economics", "Strategic Decision Making"],
    "Data & Analytics": ["SQL", "Python", "Excel", "Data Interpretation", "Cohort Analysis", "A/B Testing",
                         "Statistical Analysis", "Root Cause Analysis", "Dashboard and Reporting"],
    "Case Studies": ["Business Case", "Product Case", "Marketing Case", "Growth Case", "Strategy Case",
                     "Analytical Case", "Market Sizing Case"],
}

CASE_CATEGORIES: dict[str, list[str]] = {
    "Product Management": ["Feature Design", "User Journey", "User Flow", "Workflow Optimization", "PRD",
                           "Product Strategy", "Experimentation", "User Research", "Conversion Optimization",
                           "Product Analytics"],
    "Marketing": ["Campaign Strategy", "Performance Marketing", "Channel Optimization", "Brand Marketing",
                  "Customer Segmentation", "User Acquisition", "Marketing Analytics", "ROI Optimization"],
    "Growth": ["Acquisition", "Activation", "Retention", "Referral", "Incentive Design", "Growth Experiments",
               "Marketplace Growth", "Go-to-Market Strategy"],
    "Sales & Business Development": ["Lead Generation", "Pipeline Management", "Account Management",
                                     "Sales Conversion", "Negotiation", "Revenue Growth",
                                     "Client Relationship Management"],
    "Strategy & Operations": ["Market Entry", "Market Sizing", "Competitive Analysis", "Operational Efficiency",
                              "Supply-Demand Optimization", "Unit Economics", "Business Strategy",
                              "Cross-functional Execution"],
    "Data & Analytics": ["SQL Analysis", "Python Analysis", "Dashboard Development", "Cohort Analysis",
                         "Funnel Analysis", "A/B Testing", "Statistical Testing", "Business Insights"],
}

COMPETENCIES = [
    "Communication", "Analytical Thinking", "Structured Problem Solving", "User Empathy", "Product Sense",
    "Business Acumen", "Data-Driven Decision Making", "Execution", "Leadership", "Stakeholder Management",
    "Strategic Thinking", "Creativity", "Adaptability", "Ownership", "Prioritization", "Commercial Awareness",
]

SCORE_DIMENSIONS = [
    ("relevance", "Relevance", "Did I answer the actual question?"),
    ("structure", "Structure", "Was my response logically organized?"),
    ("specificity", "Specificity", "Did I provide concrete examples?"),
    ("analytical_depth", "Analytical Depth", "Did I explain the reasoning behind decisions?"),
    ("evidence", "Evidence", "Did I provide data and measurable results?"),
    ("business_understanding", "Business Understanding", "Did I understand the business context?"),
    ("ownership", "Ownership", "Was my personal contribution clear?"),
    ("role_fit", "Role Fit", "Did the answer demonstrate relevant competencies?"),
    ("communication", "Communication", "Was the response clear and concise?"),
]
DIMENSION_KEYS = [d[0] for d in SCORE_DIMENSIONS]

WEAKNESS_PATTERNS = {
    "generic_answers": "Generic Answers",
    "weak_structure": "Weak Structure",
    "insufficient_metrics": "Insufficient Metrics",
    "lack_strategic_thinking": "Lack of Strategic Thinking",
    "unclear_ownership": "Unclear Ownership",
    "weak_business_impact": "Weak Business Impact",
    "poor_follow_up": "Poor Follow-up Handling",
    "framework_difficulty": "Difficulty Applying Frameworks",
    "overly_long": "Overly Long Answers",
    "weak_communication": "Weak Communication",
}

PRACTICE_MODES = {
    "weakness": "Weakness-Based Practice",
    "high_frequency": "High-Frequency Questions",
    "thinking": "Thinking Framework Training",
    "follow_up": "Follow-up Challenge",
    "cross_role": "Cross-Role Transfer",
    "mock": "Mock Interview",
    "case_recall": "Case Recall",
    "metrics_recall": "Metrics Recall",
    "framework": "Framework Application",
}

SOCRATIC_STAGES = [
    ("testing", "What is the interviewer really testing?"),
    ("underlying_problem", "What is the underlying problem?"),
    ("key_information", "What information is important?"),
    ("structure", "What structure should you use?"),
    ("assumptions", "What assumptions are you making?"),
    ("evidence", "What evidence supports your reasoning?"),
    ("alternatives", "What alternatives should you consider?"),
    ("conclusion", "How will you communicate your conclusion?"),
]

IMPORT_CATEGORIES = [
    "Interview Records", "Project Experiences", "Marketing & Growth", "Product Management", "Sales & Business",
    "Data & Analytics", "Industry Research", "Presentations & Reports", "Personal Profile",
]

INDUSTRIES = ["Food Delivery", "Ride-hailing", "E-commerce", "Gaming", "Audiobooks", "Travel", "Fintech", "SaaS", "Other"]

# Spaced repetition (README §12.4)
REVIEW_INTERVALS = {"weak": 1, "needs_improvement": 2.5, "good": 6, "strong": 14, "mastered": 30}

# Keyword hints for offline classification. Lower-case substrings.
SUBCATEGORY_KEYWORDS: dict[tuple[str, str], list[str]] = {
    ("General", "Self Introduction"): ["introduce yourself", "walk me through your resume", "about yourself", "自我介绍"],
    ("General", "Why This Company"): ["why this company", "why do you want to work", "why us", "why join"],
    ("General", "Why This Role"): ["why this role", "why product", "why marketing", "why growth", "why this position"],
    ("General", "Career Goals"): ["five years", "5 years", "career goal", "long-term"],
    ("General", "Strengths and Weaknesses"): ["weakness", "strength", "greatest"],
    ("General", "Closing Questions"): ["questions for me", "questions for us", "anything else"],
    ("Behavioral", "Leadership"): ["led a", "lead a", "leadership", "influence without authority"],
    ("Behavioral", "Teamwork"): ["team", "collaborat"],
    ("Behavioral", "Conflict Resolution"): ["conflict", "disagree", "disagreement", "pushback"],
    ("Behavioral", "Failure and Learning"): ["fail", "mistake", "went wrong", "learn from"],
    ("Behavioral", "Adaptability"): ["ambigu", "adapt", "uncertain", "changing priorities"],
    ("Behavioral", "Ownership"): ["ownership", "took initiative", "beyond your role", "own"],
    ("Behavioral", "Stakeholder Management"): ["stakeholder", "cross-functional", "align"],
    ("Behavioral", "Communication"): ["communicat", "explain to", "non-technical"],
    ("Product Management", "Product Sense"): ["favorite product", "improve a product", "product you like", "product sense"],
    ("Product Management", "Product Design"): ["design a", "design an", "build a product for"],
    ("Product Management", "Feature Prioritization"): ["prioritiz", "trade-off", "tradeoff", "rice"],
    ("Product Management", "Product Analytics"): ["metric dropped", "north star", "success metric", "measure success"],
    ("Product Management", "Experimentation"): ["a/b test", "experiment"],
    ("Product Management", "User Research"): ["user research", "interview users", "customer insight"],
    ("Product Management", "Product Strategy"): ["product strategy", "roadmap", "vision"],
    ("Marketing", "Campaign Planning"): ["campaign", "launch plan"],
    ("Marketing", "Customer Segmentation"): ["segment", "target audience", "persona"],
    ("Marketing", "Brand Strategy"): ["brand"],
    ("Marketing", "Performance Marketing"): ["cpa", "cac", "roas", "paid", "performance marketing"],
    ("Marketing", "Channel Optimization"): ["channel", "budget allocation"],
    ("Marketing", "Attribution"): ["attribution"],
    ("Marketing", "ROI Analysis"): ["roi", "return on"],
    ("Growth", "User Acquisition"): ["acquire", "acquisition", "new users", "sign up"],
    ("Growth", "Activation"): ["activation", "onboarding", "first order"],
    ("Growth", "Retention"): ["retention", "churn", "retain"],
    ("Growth", "Referral"): ["referral", "invite"],
    ("Growth", "Growth Loops"): ["growth loop", "flywheel", "viral"],
    ("Growth", "Funnel Optimization"): ["funnel", "conversion rate", "drop-off"],
    ("Growth", "Marketplace Growth"): ["marketplace", "two-sided", "supply and demand", "drivers"],
    ("Growth", "Incentive Design"): ["incentive", "coupon", "subsid"],
    ("Sales & Business Development", "Lead Generation"): ["lead gen", "leads", "prospect"],
    ("Sales & Business Development", "Negotiation"): ["negotiat"],
    ("Sales & Business Development", "Objection Handling"): ["objection"],
    ("Sales & Business Development", "Pipeline Management"): ["pipeline"],
    ("Sales & Business Development", "Account Management"): ["account", "client relationship"],
    ("Strategy & Operations", "Market Entry"): ["enter a market", "market entry", "expand into", "launch in"],
    ("Strategy & Operations", "Market Sizing"): ["market size", "how many", "estimate the", "tam"],
    ("Strategy & Operations", "Competitive Analysis"): ["competitor", "competitive"],
    ("Strategy & Operations", "Unit Economics"): ["unit economics", "ltv", "payback", "margin"],
    ("Strategy & Operations", "Operational Efficiency"): ["operational", "efficiency", "process"],
    ("Strategy & Operations", "Supply-Demand Analysis"): ["supply-demand", "supply demand", "utilization"],
    ("Data & Analytics", "SQL"): ["sql", "query", "join"],
    ("Data & Analytics", "Python"): ["python", "pandas"],
    ("Data & Analytics", "Cohort Analysis"): ["cohort"],
    ("Data & Analytics", "A/B Testing"): ["significan", "p-value", "sample size", "statistic", "insignificant"],
    ("Data & Analytics", "Root Cause Analysis"): ["dropped", "declined", "root cause", "why did", "investigate", "decrease"],
    ("Data & Analytics", "Data Interpretation"): ["used data", "data-driven", "data to make", "analytics"],
    ("Data & Analytics", "Dashboard and Reporting"): ["dashboard", "report"],
}

SUBCATEGORY_COMPETENCIES: dict[str, list[str]] = {
    "Leadership": ["Leadership", "Ownership"], "Teamwork": ["Communication", "Stakeholder Management"],
    "Conflict Resolution": ["Stakeholder Management", "Communication"], "Failure and Learning": ["Adaptability", "Ownership"],
    "Adaptability": ["Adaptability"], "Ownership": ["Ownership", "Execution"],
    "Stakeholder Management": ["Stakeholder Management", "Communication"], "Communication": ["Communication"],
    "Product Sense": ["Product Sense", "User Empathy"], "Product Design": ["Product Sense", "User Empathy", "Creativity"],
    "Feature Prioritization": ["Prioritization", "Strategic Thinking"], "Product Analytics": ["Data-Driven Decision Making", "Analytical Thinking"],
    "Experimentation": ["Data-Driven Decision Making", "Analytical Thinking"], "User Research": ["User Empathy"],
    "Product Strategy": ["Strategic Thinking", "Product Sense"], "Campaign Planning": ["Execution", "Creativity"],
    "Customer Segmentation": ["Analytical Thinking", "User Empathy"], "Performance Marketing": ["Data-Driven Decision Making", "Commercial Awareness"],
    "Channel Optimization": ["Analytical Thinking", "Commercial Awareness"], "ROI Analysis": ["Commercial Awareness", "Analytical Thinking"],
    "User Acquisition": ["Execution", "Commercial Awareness"], "Retention": ["Analytical Thinking", "User Empathy"],
    "Referral": ["Creativity", "Execution"], "Funnel Optimization": ["Analytical Thinking", "Data-Driven Decision Making"],
    "Marketplace Growth": ["Business Acumen", "Strategic Thinking"], "Incentive Design": ["Business Acumen", "Creativity"],
    "Market Entry": ["Strategic Thinking", "Business Acumen"], "Market Sizing": ["Structured Problem Solving", "Analytical Thinking"],
    "Competitive Analysis": ["Strategic Thinking", "Business Acumen"], "Unit Economics": ["Business Acumen", "Commercial Awareness"],
    "Root Cause Analysis": ["Structured Problem Solving", "Analytical Thinking"], "Data Interpretation": ["Data-Driven Decision Making"],
    "SQL": ["Analytical Thinking"], "Self Introduction": ["Communication"], "Why This Company": ["Commercial Awareness", "Communication"],
    "Why This Role": ["Communication"], "Negotiation": ["Communication", "Commercial Awareness"],
}

CATEGORY_TO_FUNCTION = {
    "General": "General Behavioral", "Behavioral": "General Behavioral", "Product Management": "Product Management",
    "Marketing": "Marketing", "Growth": "Growth", "Sales & Business Development": "Sales",
    "Strategy & Operations": "Strategy & Operations", "Data & Analytics": "Data & Analytics", "Case Studies": "Strategy & Operations",
}
