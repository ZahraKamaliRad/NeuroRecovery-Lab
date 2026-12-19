-- ============================================================================
-- NeuroRecovery Lab - Reproducible Seed Dataset (Batch 02)
-- Description: 10 entirely fictional adult patient cases (P-001 through P-010)
-- Context: Educational research tool for psychology students studying addiction treatment
-- Safety: All records are strictly synthetic teaching constructs.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- Ensure clean idempotent state
-- ----------------------------------------------------------------------------
TRUNCATE TABLE 
    patient_data.progress_observations,
    patient_data.previous_interventions,
    patient_data.triggers_and_risk_factors,
    patient_data.substance_or_behavior_use,
    patient_data.patient_history_events,
    patient_data.patients
CASCADE;

-- ============================================================================
-- 1. SEED: patient_data.patients
-- ============================================================================

INSERT INTO patient_data.patients (
    id,
    synthetic_name,
    age,
    gender,
    occupation,
    primary_diagnosis,
    overall_severity,
    readiness_stage,
    brief_history_summary,
    synthetic_background,
    social_context,
    living_situation,
    family_history_summary,
    legal_or_employment_risk,
    suggested_research_questions,
    is_synthetic,
    synthetic_disclaimer
) VALUES 
(
    'P-001',
    'Alex M.',
    42,
    'Male',
    'Senior Accountant',
    'Alcohol Use Disorder (Severe, with Physiological Dependence)',
    'SEVERE',
    'CONTEMPLATION',
    '12-year progressive history of heavy alcohol intake; transitioned to daily morning drinking after marital divorce 2 years ago.',
    'Synthetic Case P-001. Patient lives alone in an urban apartment. No prior formal psychiatric hospitalizations. Family history indicates probable alcohol use disorder in paternal grandfather. Currently on formal HR performance review due to tremor-related errors and Monday absenteeism.',
    'Lives alone in rented urban apartment. High social isolation; lost contact with college peer network following divorce. Estranged from ex-spouse; shared custody discussions paused.',
    'Solitary urban apartment',
    'Paternal grandfather had documented history of chronic alcohol-related complications. Mother has history of treated generalized anxiety.',
    'Formal HR workplace performance review due to Monday absenteeism and spreadsheet ledger errors caused by bilateral hand tremors.',
    '[
        "What does the WHO mhGAP guideline recommend for managing moderate-to-severe alcohol withdrawal and relapse prevention?",
        "How do acamprosate and oral naltrexone compare in efficacy according to the Cochrane 2025 review?",
        "Which psychosocial interventions show the highest adherence rates for patients returning after previous detox dropout?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-002',
    'Jordan T.',
    29,
    'Non-binary',
    'Construction Electrician',
    'Opioid Use Disorder (Severe) with Benzodiazepine Co-exposure',
    'SEVERE',
    'PREPARATION',
    'Initiated opioid use via prescription hydrocodone following a lumbar spine injury; transitioned to illicit pressed fentanyl tablets 3 years ago.',
    'Synthetic Case P-002. Lives with supportive partner. Sustained work-related lumbar disc herniation at age 24. No documented childhood trauma. High anxiety regarding physical disability and ability to perform manual trades work.',
    'Resides with cohabitating romantic partner who is supportive and trained in bystander naloxone administration. Construction trade union member, but work hours curtailed by physical fatigue.',
    'Shared suburban rental with partner',
    'No known familial substance use disorders. Younger sibling treated for adolescent depression.',
    'Threat of trade union health insurance loss due to accumulated unpaid medical leave days.',
    '[
        "What is the comparative efficacy of Opioid Agonist Maintenance Treatment (OAMT) versus detoxification alone in WHO mhGAP?",
        "How should co-occurring benzodiazepine use be managed when initiating buprenorphine or methadone?",
        "What does NIDA Principle 5 specify regarding treatment duration for chronic opioid dependency?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-003',
    'Maya R.',
    34,
    'Female',
    'Freelance Graphic Designer',
    'Stimulant Use Disorder (Severe - Methamphetamine)',
    'SEVERE',
    'CONTEMPLATION',
    '5-year history of methamphetamine use; initially used as productivity booster for late client deadlines, now experiencing severe binge-crash cycles.',
    'Synthetic Case P-003. Single, resides in rented studio. Prior diagnosis of untreated Adult ADHD at age 20. Significant debt accumulated through missed freelance milestones. Supportive sister resides out of state.',
    'Single, living alone in converted loft studio. Isolated social environment dominated by remote freelance clients. Out-of-state sister provides weekly phone check-ins.',
    'Rented studio apartment',
    'No documented family history of substance use disorders. Mother treated for thyroid disorder.',
    'Accumulated credit card debt ($34,000) from missed client deadlines and erratic binge spending; risk of eviction notice.',
    '[
        "What evidence exists in NIDA guidelines for pharmacological treatments in methamphetamine use disorder?",
        "How effective is Contingency Management (CM) compared to standard CBT for stimulant abstinence?",
        "How should co-occurring ADHD and trauma symptoms be staged during early stimulant withdrawal?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-004',
    'Liam K.',
    22,
    'Male',
    'Undergraduate Student (Computer Science)',
    'Cannabis Use Disorder (Moderate-to-Severe - High-potency extracts / Dabs)',
    'MODERATE',
    'CONTEMPLATION',
    'Daily consumption of high-potency cannabis extracts (85%+ THC) throughout undergraduate studies; presenting with amotivational syndrome and academic probation.',
    'Synthetic Case P-004. Lives in campus dormitory. Parents fund tuition and have threatened withdrawal of support if GPA drops further. History of mild generalized social anxiety.',
    'Lives in campus residence hall with roommates who also consume cannabis concentrates. Strong dependence on collegiate peer gaming subculture.',
    'Collegiate dormitory suite',
    'Father diagnosed with hypertension. Maternal uncle had chronic alcohol dependence.',
    'Official academic probation; pending university administrative suspension if semester GPA falls below 2.0.',
    '[
        "What does WHO mhGAP recommend for cannabis withdrawal syndrome management?",
        "Which behavioral strategies are most effective for youth and young adults with cannabis dependency?",
        "How does high-potency THC extract consumption correlate with psychiatric symptoms in recent reviews?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-005',
    'David S.',
    48,
    'Male',
    'Regional Sales Director',
    'Behavioral Addiction (Gambling Disorder - Severe)',
    'SEVERE',
    'ACTION',
    'Progressive 6-year escalation of smartphone-based sports gambling and digital blackjack, culminating in severe financial concealment from spouse.',
    'Synthetic Case P-005. Married with two teenage children. Upper-middle income, but has secretly depleted home equity credit line and children''s college reserve funds ($180,000 net losses). No substance use history.',
    'Married for 21 years with two dependent teenagers. Highly respected in suburban community. High acute marital tension following spousal discovery of mortgage default notice.',
    'Suburban single-family home with spouse and children',
    'Father was a habitual horse-racing bettor; no formal medical intervention recorded.',
    'Foreclosure warning on residential mortgage and legal consultation regarding second-lien default.',
    '[
        "What does WHO mhGAP guidance state regarding evidence-based psychological treatments for gambling disorder?",
        "Are there pharmacological interventions supported by clinical reviews for behavioral gambling cravings?",
        "How should crisis stabilization and financial boundary contracts be integrated into CBT for gambling?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-006',
    'Elena V.',
    38,
    'Female',
    'Senior Corporate Litigator',
    'Stimulant Use Disorder (Moderate-Severe - Intranasal Cocaine)',
    'SEVERE',
    'PREPARATION',
    '8-year pattern of intranasal cocaine use, originally confined to corporate weekend celebrations, now infiltrating midweek litigation preparations.',
    'Synthetic Case P-006. Highly accomplished legal professional at an international firm. Divorced, no dependents. High perfectionism, extreme workplace competitiveness, and deep fear of professional stigma.',
    'Lives alone in luxury high-rise condominium. High professional status; peer group consists almost entirely of corporate attorneys with normalization of alcohol and stimulant use.',
    'Private metropolitan condominium',
    'Mother treated for Major Depressive Disorder; father executive with heavy episodic drinking pattern.',
    'State Bar disciplinary inquiry warning following missed appellate court morning submission.',
    '[
        "What are the established behavioral protocols (e.g., CBT, Community Reinforcement Approach) for cocaine relapse prevention in NIDA guidelines?",
        "How does concurrent alcohol use alter cocaine toxicity and craving pathways according to research?",
        "What interventions address executive burnout without triggering stimulant cravings?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-007',
    'Marcus B.',
    53,
    'Male',
    'High School Biology Teacher',
    'Opioid Use Disorder (Moderate) with Chronic Osteoarthritis',
    'MODERATE',
    'PREPARATION',
    '7-year dependence on prescribed oxycodone for severe degenerative joint disease; current intake exceeds therapeutic dosing with doctor-shopping behaviors.',
    'Synthetic Case P-007. Resides with wife of 28 years. Passionate educator with exemplary teaching record. History of three knee arthroscopies. No criminal record or illicit street drug acquisition.',
    'Long-standing stable marriage; active in public school educational community. Strong family support from adult children and spouse.',
    'Suburban home with spouse',
    'Non-contributory; no known substance use disorders in first-degree relatives.',
    'State Prescription Drug Monitoring Program (PDMP) flagged overlapping prescriptions; loss of primary prescriber.',
    '[
        "What do clinical guidelines recommend for transitioning patients with chronic pain from high-dose full agonist opioids to buprenorphine?",
        "How does the WHO mhGAP protocol distinguish between physical tolerance and opioid use disorder in chronic pain populations?",
        "What non-opioid multimodal pain management strategies are supported by Cochrane reviews?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-008',
    'Sarah H.',
    31,
    'Female',
    'Veterinary Surgical Nurse',
    'Polysubstance Dependence (Severe - Alcohol and Benzodiazepines)',
    'CRITICAL',
    'CONTEMPLATION',
    'Co-occurring daily white wine consumption and diverted alprazolam (Xanax) use to manage severe veterinary euthanasia compassion fatigue.',
    'Synthetic Case P-008. Lives alone with two rescue dogs. High occupational burnout and secondary traumatic stress. Family history: mother diagnosed with Major Depressive Disorder.',
    'Lives alone in rural fringe cottage. Social life centered on animal rescue shelter volunteering. Withdrawn from human friendships over past 18 months.',
    'Rural cottage residence',
    'Mother treated for recurrent Major Depressive Disorder and chronic insomnia.',
    'Veterinary state regulatory licensing board audit triggered by clinic surgical drug reconciliation discrepancies.',
    '[
        "What are the emergency protocols in WHO mhGAP and Cochrane reviews for co-occurring alcohol and benzodiazepine withdrawal?",
        "Why is concurrent sedative-hypnotic and alcohol cessation considered life-threatening without medical supervision?",
        "What evidence-based psychosocial therapies address secondary traumatic stress in medical/veterinary professionals with addiction?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-009',
    'Ethan C.',
    19,
    'Male',
    'Supermarket Cashier / Part-time Student',
    'Behavioral Addiction (Gaming Disorder - Severe)',
    'MODERATE',
    'PRECONTEMPLATION',
    'Spends 12–16 hours daily playing competitive multiplayer online battle arena (MOBA) games, neglecting meals, personal hygiene, and employment.',
    'Synthetic Case P-009. Resides in family home with parents. Discontinued community college classes after failing all first-semester courses. Experiences deep social anxiety in face-to-face peer contexts.',
    'Lives with parents and younger brother. Highly tense household environment; frequent domestic shouting matches over home internet router disconnections.',
    'Family residence with parents',
    'Father has mild social anxiety; no formal addiction diagnosis.',
    'Fired from part-time retail stocker position due to chronic nocturnal fatigue and missed shifts.',
    '[
        "What diagnostic criteria are specified in ICD-11 / WHO guidelines for Gaming Disorder?",
        "What psychosocial interventions have documented efficacy for adolescent and young adult internet gaming addiction?",
        "How do sleep hygiene and behavioral activation protocols integrate with CBT for digital behavioral addictions?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
),
(
    'P-010',
    'Chloe N.',
    26,
    'Female',
    'Customer Support Specialist',
    'Cannabis and Nicotine Co-dependence (Moderate)',
    'MODERATE',
    'CONTEMPLATION',
    'Continuous dual-vaping of nicotine e-cigarettes and cannabis THC distillate throughout work-from-home shifts to cope with severe phone anxiety.',
    'Synthetic Case P-010. Works remotely from a studio apartment. Diagnosis of Social Anxiety Disorder at age 18. Highly dependent on digital devices and rarely leaves apartment except for basic necessities.',
    'Lives alone in urban apartment; fully remote employment. Social interactions almost completely restricted to text messages and gaming forums.',
    'Urban studio apartment',
    'Both parents are chronic tobacco cigarette smokers (30+ pack-year history).',
    'Risk of disciplinary review from remote employer due to slurred speech noted on customer escalation calls.',
    '[
        "What does the research literature say regarding dual-dependence cessation protocols for nicotine and cannabis co-users?",
        "How can CBT for social anxiety disorder be coordinated with substance cessation to prevent relapse?",
        "What evidence supports varenicline or bupropion for dual-use cessation according to clinical guidelines?"
    ]'::jsonb,
    TRUE,
    'SYNTHETIC RECORD: Created exclusively for addiction-treatment research education. Not a real patient, medical record, or clinical prescription.'
);

-- ============================================================================
-- 2. SEED: patient_data.patient_history_events
-- Chronological milestones for each patient (logically ordered)
-- ============================================================================

INSERT INTO patient_data.patient_history_events (
    patient_id, event_date, patient_age_at_event, event_type, title, description, severity_level, source_of_information, is_synthetic
) VALUES
-- P-001 (Alex M., Age 42 in 2026, born ~1984)
('P-001', '2005-09-15', 21, 'ONSET', 'Initiation of Weekend Binge Drinking', 'Began drinking 4-6 beers on weekend fraternity social events during senior university year.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-001', '2019-04-10', 35, 'LIFE_STRESSOR', 'Divorce and Escalation to Solitary Drinking', 'Separation and subsequent contested divorce from spouse; transitioned from social drinking to drinking 8-10 units alone at home nightly.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-001', '2023-11-04', 39, 'ESCALATION', 'Transition to Daily Morning Drinking', 'Developed physical tolerance and tremors; began consuming 2-3 shots of vodka upon waking to suppress autonomic shakes before work.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-001', '2024-03-12', 40, 'MEDICAL_COMPLICATION', 'First Inpatient Medical Detoxification', 'Admitted to community hospital detox unit following gross hand tremors, hypertension (168/104), and mild auditory hallucinosis.', 'SEVERE', 'MEDICAL_RECORDS', TRUE),
('P-001', '2025-10-18', 41, 'LEGAL_OR_DISCIPLINARY', 'Workplace Performance Review', 'Formal HR warning at accounting firm due to 6 missed Monday shifts and calculation discrepancies on tax audit reports.', 'MODERATE', 'COLLATERAL_FAMILY', TRUE),
('P-001', '2026-02-14', 42, 'ASSESSMENT', 'Presentation for Outpatient Medical Stabilization', 'Presented to research clinic seeking evaluation; reporting 14-18 daily units, severe morning tremors, and willingness to explore pharmacotherapy.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),

-- P-002 (Jordan T., Age 29 in 2026, born ~1997)
('P-002', '2021-06-20', 24, 'ONSET', 'Industrial Lumbar Injury & Opioid Prescription', 'Sustained lumbar disc herniation on commercial electrical site; prescribed hydrocodone/acetaminophen 10/325mg tid for post-operative recovery.', 'MODERATE', 'MEDICAL_RECORDS', TRUE),
('P-002', '2023-01-15', 26, 'ESCALATION', 'Transition to Street Counterfeit Tablets', 'Primary physician discontinued opioid refills; patient began purchasing street counterfeit oxycodone pills (pressed fentanyl/bromazolam) to manage intractable back spasms.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-002', '2024-04-10', 27, 'OVERDOSE_RESCUE', 'First Accidental Overdose Event', 'Found unresponsive in vehicle behind supply store; cyanotic with pin-point pupils; revived with 4mg bystander intranasal naloxone by paramedic unit.', 'CRITICAL', 'MEDICAL_RECORDS', TRUE),
('P-002', '2024-05-02', 27, 'RELAPSE_EPISODE', 'Rapid Detox Dropout & Immediate Relapse', 'Completed 7-day inpatient rapid detox; relapsed on Day 10 following acute pain flare upon returning to full electrical conduit lifting.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-002', '2025-08-19', 28, 'OVERDOSE_RESCUE', 'Second Overdose Event & Home Naloxone Rescue', 'Overdosed in apartment; partner recognized respiratory depression (<6 breaths/min) and administered home nasal naloxone.', 'CRITICAL', 'COLLATERAL_FAMILY', TRUE),
('P-002', '2026-01-22', 29, 'ASSESSMENT', 'Clinical Intake Requesting OAMT Maintenance', 'Presented with partner for comprehensive intake; seeking buprenorphine/naloxone maintenance to avoid fatal overdose while retaining trade ability.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),

-- P-003 (Maya R., Age 34 in 2026, born ~1992)
('P-003', '2012-10-01', 20, 'ONSET', 'College ADHD Misuse of Prescription Amphetamines', 'Used unprescribed mixed amphetamine salts to complete graphic design degree portfolio during senior year.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-003', '2021-03-14', 29, 'ESCALATION', 'Initiation of Smoked Methamphetamine', 'Introduced to crystal methamphetamine by a freelance contractor; smoked to maintain 72-hour design sprint deadlines.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-003', '2023-08-20', 31, 'MEDICAL_COMPLICATION', 'Excoriation Disorder and Financial Collapse', 'Developed compulsive skin picking (forearm sores), severe weight loss (-22 lbs), and defaulted on multiple freelance project contracts.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),
('P-003', '2023-11-10', 31, 'RELAPSE_EPISODE', 'Residential Rehab Discharge and Post-Discharge Relapse', 'Completed 30 days of private residential rehabilitation; relapsed within 6 weeks during an acute 120-hour client rebrand contract.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-003', '2025-12-03', 33, 'PSYCHIATRIC_CRISIS', 'Drug-Induced Psychosis and Crisis Admission', 'Brought to emergency psychiatric crisis center by police after barricading apartment door due to persecutory delusions of drone surveillance.', 'CRITICAL', 'MEDICAL_RECORDS', TRUE),
('P-003', '2026-02-05', 34, 'ASSESSMENT', 'Post-Crisis Educational Research Intake', 'Presented in guarded state accompanied by sister via tele-visit; ambivalent about giving up stimulant focus but exhausted by paranoia.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),

-- P-004 (Liam K., Age 22 in 2026, born ~2004)
('P-004', '2020-04-18', 16, 'ONSET', 'Adolescent Social Cannabis Flower Initiation', 'Began smoking cannabis joints on weekends with high school friends during remote schooling quarantine.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-004', '2023-09-02', 19, 'ESCALATION', 'Graduation to High-Potency Concentrates (Dabbing)', 'Switched to 85%+ THC butane hash oil concentrates and disposable vape cartridges in college dormitory to avoid smoke odors.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-004', '2025-02-11', 21, 'MEDICAL_COMPLICATION', 'Cannabinoid Hyperemesis Prodrome', 'Began experiencing cyclic morning nausea, abdominal cramping relieved only by prolonged hot showers, and episodic vomiting.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),
('P-004', '2025-11-15', 21, 'LEGAL_OR_DISCIPLINARY', 'Academic Probation Notification', 'Placed on university academic probation following failing marks in data structures and discrete mathematics; skipped 40% of lectures.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-004', '2026-01-30', 22, 'ASSESSMENT', 'Campus Counseling Referral for Educational Evaluation', 'Evaluated after 3 failed self-taper attempts; reports severe insomnia and night sweats whenever attempting to discontinue dabbing.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),

-- P-005 (David S., Age 48 in 2026, born ~1978)
('P-005', '2020-03-25', 42, 'ONSET', 'Casual Sports Office Pool Betting', 'Engaged in low-stakes office bracket competitions and sports betting during early COVID stay-at-home period.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-005', '2022-09-10', 44, 'ESCALATION', 'Mobile Micro-Betting App Download and Escalation', 'Downloaded multiple commercial sportsbook apps; began wagering on live in-play sports games and digital blackjack at night.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-005', '2024-06-18', 46, 'LIFE_STRESSOR', 'Compulsive Loss Chasing and HELOC Depletion', 'Incurred $60,000 in rapid betting losses; secretly drew down home equity line of credit and children''s college 529 savings to chase losses.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-005', '2025-04-12', 47, 'LEGAL_OR_DISCIPLINARY', 'Software Self-Exclusion Bypass', 'Registered on state self-exclusion list; bypassed restriction within 48 hours by purchasing an unregistered burner smartphone.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-005', '2026-01-14', 48, 'PSYCHIATRIC_CRISIS', 'Spousal Discovery and Acute Suicidal Ideation Crisis', 'Spouse discovered second mortgage foreclosure notice; patient experienced severe panic attack with passive suicidal thoughts; presented to emergency evaluation.', 'CRITICAL', 'CLINICAL_OBSERVATION', TRUE),
('P-005', '2026-02-01', 48, 'ASSESSMENT', 'Crisis Stabilization and Treatment Planning', 'Transferred financial management to spouse; actively participating in educational assessment; seeking evidence-based CBT for behavioral gambling.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),

-- P-006 (Elena V., Age 38 in 2026, born ~1988)
('P-006', '2018-06-22', 30, 'ONSET', 'Corporate Litigator Weekend Cocaine Use', 'Introduced to intranasal cocaine during a law firm partnership celebration dinner; used 1-2 lines socially on weekends.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-006', '2023-02-14', 35, 'ESCALATION', 'Midweek Escalation for 80-Hour Workweeks', 'Promoted to senior equity partner; began using cocaine on Tuesday and Thursday nights to sustain complex brief drafting and trial prep.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-006', '2025-05-19', 37, 'MEDICAL_COMPLICATION', 'Severe Chronic Rhinorrhea and Nasal Septal Thinning', 'Consulted ENT specialist under pseudonym for persistent nasal bleeding and ulceration; continued intranasal cocaine use.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-006', '2025-11-08', 37, 'LEGAL_OR_DISCIPLINARY', 'Missed Appellate Court Oral Filing', 'Suffered post-binge exhaustion crash; slept through alarm and missed 9:00 AM appellate court deadline, incurring judicial reprimand.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-006', '2026-02-10', 38, 'ASSESSMENT', 'Intake for Executive Substance Evaluation', 'Presented for confidential evaluation; reports consuming 2-3g cocaine weekly; desperate to avoid state bar license jeopardy.', 'SEVERE', 'CLINICAL_OBSERVATION', TRUE),

-- P-007 (Marcus B., Age 53 in 2026, born ~1973)
('P-007', '2019-03-12', 46, 'ONSET', 'Bilateral Knee Arthroscopy & Oxycodone Initiation', 'Post-operative management for severe degenerative osteoarthritis; prescribed oxycodone 10mg tid.', 'MILD', 'MEDICAL_RECORDS', TRUE),
('P-007', '2022-08-04', 49, 'ESCALATION', 'Tolerance Escalation & Multi-Prescriber Acquisition', 'Developed tolerance; obtained supplementary prescriptions from second regional orthopedic clinic, escalating dose to 80-120mg daily.', 'MODERATE', 'PRESCRIPTION_MONITORING', TRUE),
('P-007', '2024-04-16', 51, 'MEDICAL_COMPLICATION', 'Failed Rapid Physician Taper & Autonomic Panic', 'Primary clinic attempted rapid 50% dose taper over 5 days; patient experienced unbearable hyperalgesia, diaphoresis, and panic.', 'SEVERE', 'MEDICAL_RECORDS', TRUE),
('P-007', '2025-09-22', 52, 'LEGAL_OR_DISCIPLINARY', 'State Prescription Monitoring Program Flag', 'State PDMP locked profile due to overlapping 30-day fills from two clinics; surgeons terminated opioid prescribing privileges.', 'SEVERE', 'PRESCRIPTION_MONITORING', TRUE),
('P-007', '2026-01-18', 53, 'ASSESSMENT', 'Outpatient Chronic Pain & Opioid Transition Intake', 'Presented with wife; reports severe fear of pain recurrence, diffuse bodily aches (opioid hyperalgesia), and willingness to trial buprenorphine.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),

-- P-008 (Sarah H., Age 31 in 2026, born ~1995)
('P-008', '2021-04-10', 26, 'ONSET', 'Panic Disorder Diagnosis & Clonazepam Prescription', 'Prescribed clonazepam 0.5mg bid by primary doctor following acute panic attacks during veterinary school clinical rotations.', 'MILD', 'MEDICAL_RECORDS', TRUE),
('P-008', '2024-01-15', 29, 'LIFE_STRESSOR', 'Veterinary Euthanasia Trauma & Wine Escalation', 'Promoted to emergency triage lead; oversaw 12-15 emergency animal euthanasias per week; began consuming 1-2 bottles of wine nightly to sleep.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-008', '2025-06-12', 30, 'ESCALATION', 'Diversion of Alprazolam and Co-ingestion', 'Began supplementing wine with 2-4mg diverted alprazolam; took both nightly to achieve complete emotional sedation.', 'SEVERE', 'PATIENT_REPORT', TRUE),
('P-008', '2025-10-04', 30, 'MEDICAL_COMPLICATION', 'Unsupervised Withdrawal Seizure & Emergency ICU Stay', 'Attempted sudden cold-turkey cessation over a weekend; suffered grand mal seizure at home on Day 3; admitted to ICU for 48-hour intravenous diazepam infusion.', 'CRITICAL', 'MEDICAL_RECORDS', TRUE),
('P-008', '2026-02-12', 31, 'ASSESSMENT', 'Pre-detox Medical Assessment for Severe Polysubstance', 'Presented for clinical staging; recognized that current intake carries lethal seizure risk upon cessation; Contemplation stage.', 'CRITICAL', 'CLINICAL_OBSERVATION', TRUE),

-- P-009 (Ethan C., Age 19 in 2026, born ~2007)
('P-009', '2021-08-10', 14, 'ONSET', 'Casual Multiplayer Video Gaming', 'Played competitive tactical shooters with middle school friends 1-2 hours after completing homework.', 'NONE', 'PATIENT_REPORT', TRUE),
('P-009', '2024-03-15', 17, 'ESCALATION', 'Esports Clan Recruitment & Circadian Inversion', 'Joined ranked MOBA team; transitioned to streaming and playing from 8:00 PM to 6:00 AM daily; dropped high school extracurriculars.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-009', '2025-10-20', 18, 'LEGAL_OR_DISCIPLINARY', 'Community College Academic Failure & Parental Conflict', 'Failed all 5 first-semester college classes; parents disconnected home Wi-Fi; patient reacted with verbal rage and punched bedroom door.', 'MODERATE', 'COLLATERAL_FAMILY', TRUE),
('P-009', '2025-12-10', 18, 'MEDICAL_COMPLICATION', 'Nutritional Neglect & Social Withdrawal', 'Documented 15-pound weight loss, chronic conjunctival strain, complete withdrawal from face-to-face peer contact, and irregular meals.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),
('P-009', '2026-01-25', 19, 'ASSESSMENT', 'Pedagogical Case Intake for Adolescent Gaming Disorder', 'Accompanied by father; denies having a "disease" but admits profound terror regarding career future and adult responsibilities.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),

-- P-010 (Chloe N., Age 26 in 2026, born ~2000)
('P-010', '2018-09-01', 18, 'ONSET', 'Nicotine Pod Vaping for College Social Anxiety', 'Initiated vaping 5% nicotine salt pods in college dormitories to suppress tachycardia before oral presentations.', 'MILD', 'PATIENT_REPORT', TRUE),
('P-010', '2021-05-15', 21, 'ESCALATION', 'Addition of Nighttime THC Distillate Vaping', 'Added high-potency THC vape cartridges to combat nicotine-induced insomnia and evening racing thoughts.', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-010', '2024-04-10', 24, 'ESCALATION', 'Continuous Daytime Dual-Vaping During Remote Work', 'Transitioned to 100% remote inbound customer service; established alternating loop of THC (for phone anxiety) and nicotine (for alertness).', 'MODERATE', 'PATIENT_REPORT', TRUE),
('P-010', '2025-07-22', 25, 'MEDICAL_COMPLICATION', 'Chronic Pharyngeal Erythema & Financial Strain', 'Presented to urgent care with persistent non-productive cough, pharyngeal erythema, and spending >$350 monthly on vaping products.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE),
('P-010', '2026-02-08', 26, 'ASSESSMENT', 'Dual-Dependence Educational Assessment', 'Completed telehealth baseline assessment; motivated by worsening chronic cough and financial cost; ambivalent regarding unmanaged social phobia.', 'MODERATE', 'CLINICAL_OBSERVATION', TRUE);

-- ============================================================================
-- 3. SEED: patient_data.substance_or_behavior_use
-- Normalized profiles detailing substance/behavior patterns, dosages, and tolerance
-- ============================================================================

INSERT INTO patient_data.substance_or_behavior_use (
    patient_id,
    substance_or_behavior_type,
    is_primary,
    pattern_of_use,
    frequency,
    route_of_administration,
    typical_daily_dose_or_duration,
    age_of_onset,
    years_of_regular_use,
    physical_tolerance_reported,
    withdrawal_symptoms_description,
    last_used_date,
    is_synthetic
) VALUES
-- P-001 (Alex M.)
('P-001', 'ALCOHOL', TRUE, 'Daily morning drinking upon waking (2-3 units vodka) to suppress tremors, followed by steady consumption of craft beer throughout afternoon and evening.', 'DAILY', 'ORAL', '14–18 standard units daily (predominantly vodka and 8% craft ales)', 21, 12.0, TRUE, 'Severe coarse bilateral hand tremors, diaphoresis, autonomic tachycardia (HR 108), nausea, and morning retching.', '2026-02-14', TRUE),

-- P-002 (Jordan T.)
('P-002', 'ILLICIT_OPIOIDS_PRESSED_FENTANYL', TRUE, 'Smoking/inhaling vaporized counterfeit pressed oxycodone tablets (M30 style containing fentanyl and bromazolam) every 3–4 hours.', 'CONTINUOUS_THROUGHOUT_DAY', 'INHALATION_SMOKED', '4–6 pressed tablets daily (variable illicit fentanyl concentration)', 24, 3.5, TRUE, 'Severe pupillary dilation, piloerection, rhinorrhea, severe lumbar muscle spasms, intractable abdominal cramping, autonomic agitation within 8 hours of cessation.', '2026-01-22', TRUE),
('P-002', 'ILLICIT_BENZODIAZEPINES_BROMAZOLAM', FALSE, 'Inadvertent daily co-exposure via pressed street opioid tablets containing bromazolam adulterants.', 'DAILY', 'INHALATION_SMOKED', 'Unknown adulterated concentration in counterfeit pills', 26, 2.0, TRUE, 'Probound rebound anxiety, sensory hypersensitivity, and sleep architecture fragmentation upon missed dosing.', '2026-01-22', TRUE),

-- P-003 (Maya R.)
('P-003', 'METHAMPHETAMINE', TRUE, 'Binge-crash cycles: 72–96 hours of continuous crystal methamphetamine smoking during design sprints, followed by 36–48 hours of exhaustion crash and hypersomnia.', 'EPISODIC_BINGE', 'INHALATION_SMOKED', '0.5–1.0 grams per 72-hour binge episode', 29, 5.0, TRUE, 'Severe anhedonia, profound psychomotor slowing, hyperphagia, intense depressive dysphoria, and drug cravings lasting 10–14 days post-crash.', '2026-02-02', TRUE),

-- P-004 (Liam K.)
('P-004', 'CANNABIS_HIGH_POTENCY_CONCENTRATES', TRUE, 'Continuous vaporizing of 85%+ THC butane hash oil extracts (dabbing) and 510-thread cartridges from waking until sleep.', 'CONTINUOUS_THROUGHOUT_DAY', 'INHALATION_VAPORIZED', 'Approx 1 gram of 85% THC concentrate every 3 days (~300mg THC/day)', 16, 4.0, TRUE, 'Severe sleep-onset insomnia, vivid nightmares, drenching night sweats, loss of appetite, morning irritability, and restlessness starting 24h post-cessation.', '2026-01-30', TRUE),

-- P-005 (David S.)
('P-005', 'ONLINE_SPORTS_BETTING_AND_CASINO', TRUE, 'Compulsive daily mobile wagering on live sports games, in-play proposition bets, and digital blackjack apps; frequent wagering during business hours and late nights.', 'DAILY', 'DIGITAL_APP', '4–6 hours daily spent on gambling apps; $500–$2,500 daily wager volume during loss chasing', 42, 6.0, TRUE, 'Intense psychological restlessness, autonomic panic, irritability, somatic chest tightness, and compulsive urge to place wagers when restricted.', '2026-01-14', TRUE),

-- P-006 (Elena V.)
('P-006', 'COCAINE_INTRANASAL', TRUE, 'Intranasal powder cocaine used in binge clusters: Friday night social events plus Tuesday/Thursday night litigation trial preparation.', 'MULTIPLE_TIMES_DAILY', 'INTRANASAL', '2.0–3.0 grams per week in divided doses', 30, 8.0, TRUE, 'Severe post-use exhaustion crash, vivid drug dreams, intense dysphoric mood, hyperarousal, and marked craving peaks at 48 hours post-binge.', '2026-02-07', TRUE),
('P-006', 'ALCOHOL', FALSE, 'Consumes 3-5 glasses of wine at firm dinners; serves as primary conditioned craving trigger for intranasal cocaine.', 'WEEKENDS_ONLY', 'ORAL', '3–5 glasses of wine per social corporate dinner', 22, 16.0, FALSE, 'None reported; patient does not experience physical alcohol withdrawal tremors.', '2026-02-07', TRUE),

-- P-007 (Marcus B.)
('P-007', 'PRESCRIPTION_OPIOIDS_OXYCODONE', TRUE, 'Scheduled and breakthrough oral oxycodone consumption obtained across two prescribing clinics for chronic severe knee osteoarthritis.', 'DAILY', 'ORAL', '80–120 mg oral oxycodone daily (exceeding initial 30mg/day prescription)', 46, 7.0, TRUE, 'Opioid-induced hyperalgesia (diffuse exaggerated joint pain), lacrimation, yawning, piloerection, restless legs, and autonomic diaphoresis within 12h of missed dose.', '2026-01-18', TRUE),

-- P-008 (Sarah H.)
('P-008', 'ALCOHOL', TRUE, 'Nightly consumption of 1 to 2 standard 750ml bottles of white wine to induce unconsciousness and suppress animal euthanasia flashbacks.', 'DAILY', 'ORAL', '8–12 standard units nightly (1–2 bottles of Pinot Grigio)', 21, 10.0, TRUE, 'Morning shakes, diaphoresis, tachycardia (resting HR 104), and acute rebound anxiety.', '2026-02-12', TRUE),
('P-008', 'BENZODIAZEPINES_ALPRAZOLAM', TRUE, 'Co-ingestion of diverted alprazolam simultaneously with wine each evening to deepen sedation.', 'DAILY', 'ORAL', '2.0–4.0 mg alprazolam nightly (diverted clinic supply)', 26, 5.0, TRUE, 'High risk for life-threatening withdrawal: history of documented grand mal seizure on Day 3 of sudden cessation in 2025.', '2026-02-12', TRUE),

-- P-009 (Ethan C.)
('P-009', 'INTERNET_GAMING_DISORDER', TRUE, 'Continuous immersion in ranked multiplayer online battle arena (MOBA) games, competing in online ladder rankings from evening until dawn.', 'CONTINUOUS_THROUGHOUT_DAY', 'DIGITAL_APP', '12–16 hours daily continuous screen time; skips meals and personal hygiene', 14, 5.0, TRUE, 'Severe emotional dysregulation, verbal hostility, physical property damage, insomnia, and profound boredom when devices are removed.', '2026-01-25', TRUE),

-- P-010 (Chloe N.)
('P-010', 'NICOTINE_SALT_VAPOR', TRUE, 'Frequent inhalation of 50mg/ml (5%) nicotine salt disposable e-cigarettes every 10–15 minutes throughout 8-hour remote work shift.', 'CONTINUOUS_THROUGHOUT_DAY', 'INHALATION_VAPORIZED', '1 disposable 5000-puff pod every 5 days (~1.0ml 50mg/ml nicotine liquid daily)', 18, 8.0, TRUE, 'Severe nicotine cravings, somatic tension, irritability, difficulty concentrating, headache, and restlessness within 60 minutes of last inhalation.', '2026-02-08', TRUE),
('P-010', 'CANNABIS_DISTILLATE_VAPOR', TRUE, 'Inhalation of high-THC distillate cartridges in evening and during high-stress customer support calls to dampen tachycardia.', 'MULTIPLE_TIMES_DAILY', 'INHALATION_VAPORIZED', '0.5 grams THC distillate cartridge every 4 days', 21, 5.0, TRUE, 'Sleep-onset insomnia, appetite suppression, and heightened somatic panic when unable to vape cannabis before bed.', '2026-02-08', TRUE);

-- ============================================================================
-- 4. SEED: patient_data.triggers_and_risk_factors
-- Internal/external triggers, environmental cues, and modifiability
-- ============================================================================

INSERT INTO patient_data.triggers_and_risk_factors (
    patient_id, category, trigger_description, impact_level, is_modifiable, coping_strategy_attempted, notes, is_synthetic
) VALUES
-- P-001 (Alex M.)
('P-001', 'EMOTIONAL_INTERNAL', 'Unstructured solitary evenings in empty apartment with feelings of domestic loneliness.', 'HIGH', TRUE, 'Turning on television for background noise; ineffective against rumination.', 'Strongly correlated with transition from beer to spirits.', TRUE),
('P-001', 'OCCUPATIONAL_WORK', 'Quarterly financial reporting deadlines and high-stress tax accounting audit periods.', 'HIGH', TRUE, 'Working late into the night at office; triggered increased morning tremors.', 'Primary stressor leading to Monday absenteeism.', TRUE),
('P-001', 'ENVIRONMENTAL', 'Walking past former regular neighborhood tavern during evening pedestrian commute from metro.', 'MODERATE', TRUE, 'Taking alternate subway exit route; partially successful when motivated.', 'Visual cue trigger.', TRUE),
('P-001', 'BIOLOGICAL_PHYSICAL', 'Severe morning hand tremors and autonomic retching upon waking.', 'HIGH', FALSE, 'Drinking 2 shots of vodka immediately on waking to steady hands.', 'Classic physiological withdrawal relief loop.', TRUE),

-- P-002 (Jordan T.)
('P-002', 'BIOLOGICAL_PHYSICAL', 'Intractable lower back pain flares and muscular spasms following heavy conduit pulling.', 'HIGH', TRUE, 'Applying heating pads and over-the-counter NSAIDs (inadequate pain relief).', 'Underlying chronic neuropathic etiology.', TRUE),
('P-002', 'SOCIAL_PEER', 'Coworkers on industrial job sites who openly consume pressed opioid pills and share supplier contacts.', 'HIGH', TRUE, 'Attempted to eat lunch in work van away from crew.', 'Peer workplace social reinforcement.', TRUE),
('P-002', 'FINANCIAL', 'Acute panic over impending mortgage default and loss of trade union disability benefits.', 'HIGH', FALSE, 'Overworking despite spinal pain, accelerating relapse loop.', 'Structural economic risk.', TRUE),

-- P-003 (Maya R.)
('P-003', 'OCCUPATIONAL_WORK', 'Tight 48-hour graphic design client delivery deadlines with impending milestone penalties.', 'HIGH', TRUE, 'Creating color-coded project calendars; abandoned during manic sprints.', 'Perfectionistic anxiety and deadline avoidance.', TRUE),
('P-003', 'EMOTIONAL_INTERNAL', 'Perceived creative block and terror that without stimulants she lacks artistic talent.', 'HIGH', TRUE, 'None documented; internal core cognitive distortion.', 'Critical therapeutic target for CBT.', TRUE),
('P-003', 'ENVIRONMENTAL', 'Solitary nighttime studio lighting and isolation in loft apartment.', 'MODERATE', TRUE, 'Working at public coffee shops; discontinued due to surveillance paranoia.', 'Environmental cue trigger.', TRUE),

-- P-004 (Liam K.)
('P-004', 'EMOTIONAL_INTERNAL', 'Severe test anxiety and anticipatory dread before computer science coding exams.', 'HIGH', TRUE, 'Binge studying while vaping cannabis.', 'Self-medication for performance anxiety.', TRUE),
('P-004', 'SOCIAL_PEER', 'Roommates and dorm suite peers who host nightly online gaming and dabbing sessions.', 'HIGH', TRUE, 'Closing bedroom door; ineffective due to lingering concentrate vapor smell.', 'High peer pressure in shared living space.', TRUE),
('P-004', 'BIOLOGICAL_PHYSICAL', 'Inability to initiate sleep without cannabis and morning nausea (hyperemesis prodrome).', 'HIGH', FALSE, 'Taking 45-minute hot showers each morning to relieve abdominal spasms.', 'Direct physiological cannabinoid receptor trigger.', TRUE),

-- P-005 (David S.)
('P-005', 'OCCUPATIONAL_WORK', 'Quarterly sales quota review meetings and executive corporate commission stress.', 'HIGH', TRUE, 'Reviewing sales spreadsheets obsessively.', 'Workplace pressure triggers urge to escape via betting.', TRUE),
('P-005', 'ENVIRONMENTAL', 'Mobile push notifications from sportsbook apps offering "free $200 bonus bets" and live game alerts.', 'HIGH', TRUE, 'Turning phone on silent; subsequently disabled silent mode during NFL games.', 'Digital cue conditioning.', TRUE),
('P-005', 'FINANCIAL', 'Severe panic when reviewing depleted bank balances, creating urgent compulsion to "win back losses".', 'HIGH', FALSE, 'Applying for secret high-interest credit lines.', 'Classic "loss chasing" behavioral trap.', TRUE),

-- P-006 (Elena V.)
('P-006', 'OCCUPATIONAL_WORK', 'Appellate litigation filing deadlines and multi-million dollar corporate arbitration hearings.', 'HIGH', TRUE, 'Hiring junior associates to draft research memos.', 'Professional perfectionism.', TRUE),
('P-006', 'SOCIAL_PEER', 'Corporate client celebratory dinners where fine wine and champagne are freely consumed.', 'HIGH', TRUE, 'Ordering sparkling water initially; relapses to wine by course two.', 'Alcohol intake consistently triggers cocaine craving (cocaethylene).', TRUE),
('P-006', 'EMOTIONAL_INTERNAL', 'Deep existential fear of appearing intellectually inadequate or losing legal partner status.', 'HIGH', TRUE, 'Concealing vulnerabilities; refusal to participate in group therapy.', 'Stigma-related treatment barrier.', TRUE),

-- P-007 (Marcus B.)
('P-007', 'BIOLOGICAL_PHYSICAL', 'Prolonged standing during 90-minute high school biology laboratory instructional classes.', 'HIGH', TRUE, 'Using high laboratory stool; difficult to demonstrate experiments from seated position.', 'Direct biomechanical knee joint stress.', TRUE),
('P-007', 'ENVIRONMENTAL', 'Weather fronts with sudden barometric pressure drops exacerbating degenerative joint inflammation.', 'MODERATE', FALSE, 'Checking weather radar apps with anticipatory anxiety.', 'Weather-associated pain spikes.', TRUE),
('P-007', 'EMOTIONAL_INTERNAL', 'Anticipatory panic that opioid pills will run out before monthly refill date.', 'HIGH', TRUE, 'Counting remaining pills multiple times per day.', 'Pharmacological dependency anxiety.', TRUE),

-- P-008 (Sarah H.)
('P-008', 'OCCUPATIONAL_WORK', 'Performing elective and emergency euthanasias on beloved family pets in veterinary surgery.', 'HIGH', TRUE, 'Attempting to de-brief with nursing colleagues; inadequate for moral injury.', 'Direct secondary traumatic stress / compassion fatigue.', TRUE),
('P-008', 'EMOTIONAL_INTERNAL', 'Severe evening flashbacks and visceral guilt regarding animal suffering.', 'HIGH', TRUE, 'Watching television comedies; overpowered by intrusive thoughts.', 'Post-traumatic stress symptoms.', TRUE),
('P-008', 'BIOLOGICAL_PHYSICAL', 'Profound rebound panic, palpitations, and fine tremors when alprazolam blood levels drop.', 'HIGH', FALSE, 'Co-ingesting white wine to potentiate GABAergic sedation.', 'Lethal dual sedative dependence loop.', TRUE),

-- P-009 (Ethan C.)
('P-009', 'FAMILIAL', 'Direct parental confrontation demanding that he apply for retail jobs and pay rent.', 'HIGH', TRUE, 'Retreating to bedroom and locking door.', 'Family tension drives escape into virtual world.', TRUE),
('P-009', 'SOCIAL_PEER', 'Real-world face-to-face peer encounters where patient feels socially inept and clumsy.', 'HIGH', TRUE, 'Avoiding all in-person gatherings; communicating exclusively via Discord.', 'Severe social phobia.', TRUE),
('P-009', 'ENVIRONMENTAL', 'In-game seasonal tournament ladder resets offering limited-edition virtual cosmetic trophies.', 'MODERATE', TRUE, 'None attempted; patient prioritizes virtual rank over biological health.', 'Algorithmic reward schedule in gaming.', TRUE),

-- P-010 (Chloe N.)
('P-010', 'OCCUPATIONAL_WORK', 'Incoming hostile phone calls from screaming, dissatisfied retail customers.', 'HIGH', TRUE, 'Muting headset for 5 seconds to take deep vape inhalations.', 'Immediate escape coping mechanism.', TRUE),
('P-010', 'EMOTIONAL_INTERNAL', 'Agoraphobic panic and tachycardia when having to leave apartment for groceries.', 'HIGH', TRUE, 'Using grocery delivery apps exclusively to avoid human contact.', 'Severe social anxiety.', TRUE),
('P-010', 'ENVIRONMENTAL', 'Presence of vape devices on desk next to computer mouse within continuous arm''s reach.', 'HIGH', TRUE, 'Placing vape in desk drawer; retrieved within 15 minutes.', 'Motor automaticity and hand-to-mouth habit.', TRUE);

-- ============================================================================
-- 5. SEED: patient_data.previous_interventions
-- Past treatments, modalities, adherence, outcomes, and barriers to recovery
-- ============================================================================

INSERT INTO patient_data.previous_interventions (
    patient_id,
    intervention_type,
    modality_or_medication,
    approx_start_date,
    approx_end_date,
    duration_weeks,
    completion_status,
    reported_outcome,
    perceived_barriers_or_reasons_for_relapse,
    is_synthetic
) VALUES
-- P-001 (Alex M.)
('P-001', 'INPATIENT_DETOX', 'Hospital Medical Detoxification (Diazepam protocol)', '2024-03-12', '2024-03-17', 0.7, 'COMPLETED', 'Successfully completed 5-day inpatient detox without withdrawal seizures; discharged home without ongoing pharmacotherapy prescription.', 'Relapsed on Day 14 post-discharge due to solitary unstructured evening and lack of craving management medication.', TRUE),
('P-001', 'OUTPATIENT_CBT', 'Outpatient Cognitive Behavioral Therapy (Relapse Prevention)', '2024-04-01', '2024-05-15', 6.0, 'DISCONTINUED_PREMATURELY', 'Attended 6 weekly sessions; learned trigger identification but struggled with homework compliance.', 'Dropped out following work audit crunch; felt therapist did not understand corporate accounting pressure.', TRUE),
('P-001', 'PHARMACOTHERAPY', 'Oral Disulfiram (Antabuse) 250mg daily', '2024-06-01', '2024-06-18', 2.5, 'DISCONTINUED_PREMATURELY', 'Maintained total abstinence for 18 days.', 'Discontinued medication due to severe persistent nausea and metallic taste; resumed drinking within 48 hours.', TRUE),
('P-001', 'MUTUAL_HELP_GROUP', 'Alcoholics Anonymous (12-Step Community Meetings)', '2024-08-05', '2024-08-19', 2.0, 'ATTENDED_FEW_SESSIONS', 'Attended 3 local evening meetings.', 'Felt alienated by spiritual framing and requirement to identify as "powerless"; felt uncomfortable encountering neighbors.', TRUE),

-- P-002 (Jordan T.)
('P-002', 'EMERGENCY_RESCUE', 'Emergency Department Naloxone Rescue x2', '2024-04-10', '2024-04-10', 0.1, 'EMERGENCY_ONLY', 'Successful reversal of fatal opioid overdose with 4mg intranasal naloxone; observed for 4 hours and discharged against medical advice.', 'Refused inpatient hospital admission due to lack of insurance and fear of losing construction job.', TRUE),
('P-002', 'INPATIENT_DETOX', 'Inpatient Rapid Opioid Detoxification (Clonidine + Symptom management)', '2024-05-02', '2024-05-09', 1.0, 'COMPLETED', 'Completed 7-day withdrawal taper in residential detox; achieved zero opioid metabolites at discharge.', 'Immediate relapse on Day 10 upon returning to physical trade labor; acute back pain flare overwhelmed coping capacity.', TRUE),
('P-002', 'MUTUAL_HELP_GROUP', 'Peer Recovery Support Specialist Engagement', '2025-09-01', '2025-11-01', 8.5, 'COMPLETED', 'Weekly meetings with certified peer recovery specialist; partner attended two joint education sessions on overdose prevention.', 'Peer support provided emotional stability but could not eliminate biological opioid cravings or back spasms without pharmacotherapy.', TRUE),

-- P-003 (Maya R.)
('P-003', 'RESIDENTIAL_REHAB', '30-Day Inpatient Residential Substance Rehabilitation', '2023-11-10', '2023-12-10', 4.3, 'COMPLETED', 'Maintained 30 days abstinence within structured therapeutic community; completed individual and art therapy modules.', 'Relapsed within 6 weeks post-discharge when faced with an urgent 120-hour freelance design sprint; no anti-craving medications available.', TRUE),
('P-003', 'MUTUAL_HELP_GROUP', 'SMART Recovery Mutual-Help Meetings', '2024-01-15', '2024-02-28', 6.0, 'ATTENDED_FEW_SESSIONS', 'Attended 4 online meetings; appreciated cognitive reframing of urges.', 'Discontinued attendance during a 4-day stimulant binge cycle; felt ashamed to return after relapse.', TRUE),
('P-003', 'EMERGENCY_RESCUE', '24-Hour Emergency Crisis Observation for Amphetamine Psychosis', '2025-12-03', '2025-12-04', 0.1, 'EMERGENCY_ONLY', 'Stabilized with oral olanzapine 10mg; resolution of acute persecutory surveillance delusions after 18 hours of sleep.', 'Referred to outpatient dual-diagnosis clinic; attended initial intake appointment.', TRUE),

-- P-004 (Liam K.)
('P-004', 'MOTIVATIONAL_INTERVIEWING', 'Campus Counseling Center Brief Motivational Enhancement Therapy', '2025-11-20', '2025-12-05', 2.0, 'ATTENDED_FEW_SESSIONS', 'Completed 2 sessions of motivational interviewing exploring the relationship between cannabis use and memory decline.', 'Semester ended for winter break; lost contact with counselor and did not resume in spring semester.', TRUE),
('P-004', 'SELF_GUIDED_TAPER', 'Self-Guided Cannabis Weaning Attempts x3', '2025-06-01', '2025-06-14', 2.0, 'DISCONTINUED_PREMATURELY', 'Attempted to cut dabbing from 6 times/day to once before bed.', 'Relapsed on Day 4 due to unbearable insomnia, vivid nightmares, and night sweats; returned to baseline usage.', TRUE),

-- P-005 (David S.)
('P-005', 'DIGITAL_SELF_EXCLUSION', 'State Gaming Commission Self-Exclusion Registry & App Blocking', '2025-04-12', '2025-04-14', 0.3, 'DISCONTINUED_PREMATURELY', 'Registered on state database and installed Gamban software on personal iPhone.', 'Bypassed restriction within 48 hours by purchasing a prepaid Android burner phone with cash to access offshore sportsbooks.', TRUE),
('P-005', 'MUTUAL_HELP_GROUP', 'Gamblers Anonymous (GA) 12-Step Fellowship', '2025-05-02', '2025-05-16', 2.0, 'ATTENDED_FEW_SESSIONS', 'Attended 2 meetings in church basement.', 'Overwhelmed by shame and terror that someone would discover his corporate identity or the scale of his $180k debt; did not speak.', TRUE),
('P-005', 'FAMILY_COUNSELING', 'Marital Crisis Financial Restructuring Session', '2026-01-20', '2026-01-20', 0.1, 'ACTIVE', 'Joint session with spouse and certified financial counselor; voluntarily transferred all bank credentials and power of attorney to spouse.', 'Ongoing; patient demonstrates high relief at no longer maintaining financial deception.', TRUE),

-- P-006 (Elena V.)
('P-006', 'EXECUTIVE_PSYCHOTHERAPY', 'Private Outpatient Psychodynamic Psychotherapy', '2024-03-01', '2024-11-30', 39.0, 'DISCONTINUED_PREMATURELY', 'Addressed childhood perfectionism, parental expectations, and workplace burnout in 45-minute weekly sessions.', 'Patient deliberately concealed all cocaine use from the therapist due to fear of record subpoena and losing her legal license.', TRUE),
('P-006', 'SELF_GUIDED_TAPER', 'Self-Guided "Cold Turkey" Cocaine Abstinence Trial', '2025-08-01', '2025-08-22', 3.0, 'DISCONTINUED_PREMATURELY', 'Achieved 21 days of stimulant abstinence during a scheduled vacation abroad.', 'Relapsed on the first evening back in the office when preparing for a high-stakes federal deposition.', TRUE),

-- P-007 (Marcus B.)
('P-007', 'PHYSICAL_THERAPY', 'Structured Outpatient Physical Therapy for Osteoarthritis', '2024-01-10', '2024-04-03', 12.0, 'COMPLETED', 'Completed 24 sessions of quadriceps strengthening and low-impact aquatic therapy.', 'Modest improvement in mobility, but severe bone-on-bone pain persisted; did not reduce reliance on high-dose oxycodone.', TRUE),
('P-007', 'SELF_GUIDED_TAPER', 'Physician-Mandated Rapid Opioid Taper', '2024-04-16', '2024-04-21', 0.7, 'DISCONTINUED_PREMATURELY', 'Prescribing physician reduced daily oxycodone from 100mg to 50mg over 5 days.', 'Severe withdrawal symptoms (vomiting, autonomic storm, hyperalgesia) forced emergency department visit; physician reinstated original dose.', TRUE),

-- P-008 (Sarah H.)
('P-008', 'OUTPATIENT_CBT', 'Outpatient Psychiatric Evaluation for Panic Disorder', '2022-03-10', '2022-05-10', 8.5, 'DISCONTINUED_PREMATURELY', 'Prescribed low-dose clonazepam and provided basic breathing retraining exercises.', 'Terminated care when psychiatrist flagged duplicate sedative prescriptions from clinic inventory.', TRUE),
('P-008', 'SELF_GUIDED_TAPER', 'Unsupervised Abrupt Cold-Turkey Dual Cessation', '2025-10-01', '2025-10-04', 0.4, 'DISCONTINUED_PREMATURELY', 'Patient attempted to stop both wine and alprazolam simultaneously at home without medical oversight.', 'Suffered grand mal withdrawal seizure on Day 3; admitted to ICU; demonstrates absolute contraindication of unmonitored sedative detox.', TRUE),

-- P-009 (Ethan C.)
('P-009', 'FAMILY_COUNSELING', 'Parent-Child Conflict Resolution Counseling', '2025-11-05', '2025-11-05', 0.1, 'ATTENDED_FEW_SESSIONS', 'Attended single intake session with family therapist following physical conflict over Wi-Fi router.', 'Patient sat with arms crossed, refused to speak, and stated that counseling was "a conspiracy to force him into a minimum-wage job".', TRUE),
('P-009', 'DIGITAL_SELF_EXCLUSION', 'Parentally Enforced Device Confiscation & Router Blacklisting', '2025-10-21', '2025-10-24', 0.4, 'DISCONTINUED_PREMATURELY', 'Parents confiscated computer power cable and locked router.', 'Produced intense escalation of verbal rage and physical wall punching; parents returned hardware to de-escalate domestic crisis.', TRUE),

-- P-010 (Chloe N.)
('P-010', 'PHARMACOTHERAPY', 'Transdermal Nicotine Patch Replacement (21mg/24h)', '2025-06-01', '2025-06-08', 1.0, 'DISCONTINUED_PREMATURELY', 'Applied 21mg patch daily for 7 days.', 'Developed severe pruritic contact dermatitis and erythematous rash under patch; missed the oral hand-to-mouth motor habit.', TRUE),
('P-010', 'PHARMACOTHERAPY', 'Nicotine Polacrilex Gum (4mg as needed)', '2025-08-10', '2025-09-01', 3.0, 'DISCONTINUED_PREMATURELY', 'Used 6-8 pieces of nicotine gum daily; achieved 40% reduction in e-cigarette puffing.', 'Experienced jaw fatigue, hiccoughs, and dyspepsia; abandoned gum during a high-stress customer escalation shift and resumed full vaping.', TRUE);

-- ============================================================================
-- 6. SEED: patient_data.progress_observations
-- Baseline clinical assessments, examination signs, lab findings, and study notes
-- ============================================================================

INSERT INTO patient_data.progress_observations (
    patient_id,
    observation_date,
    readiness_stage,
    observed_behavioral_signs,
    mental_status_exam_summary,
    physical_exam_findings,
    vital_signs,
    biomarkers_or_lab_findings,
    current_progress_notes,
    immediate_goals,
    pedagogical_discussion_points,
    is_synthetic
) VALUES
-- P-001 (Alex M.)
(
    'P-001',
    '2026-02-14',
    'CONTEMPLATION',
    'Fine bilateral postural tremors in hands during finger-to-nose testing, mild forehead diaphoresis, guarded affect when discussing alcohol units, marked cognitive fatigue after 25 minutes of clinical interview.',
    'Alert and oriented x4. Speech clear but hesitant. Mood: anxious and depressed. Affect: restricted and guarded. Thought process: goal-directed without psychosis. Insight: moderate (acknowledges liver risk). Judgment: fair.',
    'Bilateral postural hand tremor; mild scleral icterus; palmar erythema; hepatomegaly palpable 2cm below costal margin with mild tenderness. No ascites or asterixis.',
    '{"bp": "142/92", "hr_bpm": 104, "rr": 18, "temp_c": 37.1}'::jsonb,
    '{"ast_u_l": 118, "alt_u_l": 56, "ast_alt_ratio": 2.1, "ggt_u_l": 340, "platelets_k_ul": 142, "bac_g_dl": 0.04}'::jsonb,
    'Day 4 of outpatient withdrawal monitoring. CIWA-Ar score 14 (moderate withdrawal). Expresses high fear of medical complications after learning about elevated AST/ALT ratio.',
    'Complete medically supervised withdrawal taper; evaluate pharmacological options for relapse prevention that avoid hepatic metabolism (e.g., acamprosate).',
    'Case P-001 highlights the crucial distinction between acamprosate (renally excreted, safe in hepatic impairment) and oral naltrexone (carries black-box warning for hepatotoxicity at high doses) according to Cochrane 2025 reviews.',
    TRUE
),

-- P-002 (Jordan T.)
(
    'P-002',
    '2026-01-22',
    'PREPARATION',
    'Pupillary constriction (2mm), yawning, restlessness, visible piloerection on forearms during withdrawal assessment, guarded posture holding lower lumbar back.',
    'Alert and oriented x4. Speech slightly slowed. Mood: distressed. Affect: anxious and exhausted. No suicidal or homicidal ideation. High motivation to initiate pharmacotherapy.',
    'Restlessness, lacrimation, rhinorrhea, diffuse lumbar tenderness on palpation, healed superficial track marks along left forearm cephalic vein. No abscesses or systemic infection.',
    '{"bp": "136/88", "hr_bpm": 96, "rr": 20, "temp_c": 36.8}'::jsonb,
    '{"urine_tox_screen": {"fentanyl": "POSITIVE", "opiates_morphine": "NEGATIVE", "benzodiazepines_bromazolam": "POSITIVE", "oxycodone": "NEGATIVE", "cannabis": "NEGATIVE"}}'::jsonb,
    'Clinical Opiate Withdrawal Scale (COWS) score: 13 (moderate withdrawal). Partner present, highly supportive, and holds active naloxone kit. Patient explicitly requests Opioid Agonist Maintenance Treatment (OAMT).',
    'Initiate low-dose buprenorphine micro-induction (Bernese method) to avoid precipitated withdrawal; manage co-occurring illicit benzodiazepine exposure without abrupt cessation.',
    'Demonstrates the life-saving role of OAMT over detox-alone in fentanyl/bromazolam polysubstance use; illustrates WHO mhGAP guideline protocols for buprenorphine vs methadone maintenance.',
    TRUE
),

-- P-003 (Maya R.)
(
    'P-003',
    '2026-02-05',
    'CONTEMPLATION',
    'Rapid pressured speech, prominent hypervigilance (frequently glancing at clinic room door and windows), visible excoriation scabs on bilateral forearms, psychomotor agitation.',
    'Alert, oriented x4. Speech: rapid, pressured, volume slightly elevated. Thought process: circumstantial, hyper-focused on client deadlines and digital security. No overt auditory hallucinations today; residual ideas of reference. Insight: poor to fair.',
    'Significant underweight (BMI 18.2); multiple excoriation lesions on bilateral forearms in various healing stages; hyperactive deep tendon reflexes (3+); dry oral mucosa with early dental erosion.',
    '{"bp": "138/90", "hr_bpm": 112, "rr": 19, "temp_c": 37.2}'::jsonb,
    '{"urine_tox_screen": {"methamphetamine": "POSITIVE", "amphetamines": "POSITIVE", "cocaine": "NEGATIVE", "thc": "NEGATIVE"}}'::jsonb,
    'Day 3 post-binge. Patient is exhausted, sleeping 14 hours per day at sister''s residence. Highly ambivalent: receptive to structure but fears that sobriety will destroy her creative freelance career.',
    'Establish consistent sleep and nutritional routine; introduce Contingency Management (CM) framework and motivational enhancement before staging Adult ADHD reassessment.',
    'Illustrates NIDA Principles regarding the lack of approved pharmacological substitution for methamphetamine; emphasizes Contingency Management (CM) as the most effective psychosocial intervention for stimulant abstinence.',
    TRUE
),

-- P-004 (Liam K.)
(
    'P-004',
    '2026-01-30',
    'CONTEMPLATION',
    'Blunted affect, delayed processing speed in verbal recall tests, bloodshot conjunctivae, mild irritability when discussing parental GPA ultimatum, restless leg movements.',
    'Alert, oriented x4. Speech: slow, monotone. Mood: apathetic and mildly anxious. Affect: constricted. Thought process: linear, slightly impoverished. Insight: partial (recognizes memory impairment but defends cannabis safety).',
    'Bilateral conjunctival injection; mild pharyngeal erythema; epigastric tenderness on deep palpation without guarding. Neurological exam reveals delayed verbal list learning retention (2 standard deviations below collegiate norms).',
    '{"bp": "122/78", "hr_bpm": 80, "rr": 16, "temp_c": 36.6}'::jsonb,
    '{"urine_tox_screen": {"thc_metabolites": "POSITIVE (>500 ng/ml)", "alcohol": "NEGATIVE", "cocaine": "NEGATIVE", "opiates": "NEGATIVE"}}'::jsonb,
    'Patient minimizes use stating "it is an herbal plant with no chemical additives", but is terrified of academic dismissal. Agrees to trial structured sleep hygiene and gradual concentrate weaning.',
    'Address Cannabinoid Hyperemesis prodrome; implement sleep hygiene protocol to manage withdrawal-associated insomnia without benzodiazepines; attend 4 weekly MET sessions.',
    'Explores WHO mhGAP cannabis intervention guidance, youth-specific behavioral interventions, and the neurocognitive impacts of high-potency THC concentrates (dabs) vs traditional flower.',
    TRUE
),

-- P-005 (David S.)
(
    'P-005',
    '2026-02-01',
    'ACTION',
    'Restless leg shaking, frequent compulsive glances toward smartwatch/phone (which spouse now holds), pale facies, profound emotional shame and autonomic sweating when discussing finances.',
    'Alert, oriented x4. Speech: low volume, soft-spoken, emotionally strained. Mood: depressed with profound guilt. Affect: tearful at intervals. Thought process: focused entirely on family impact; denies active suicidal plan or intent; contracting for safety in place. Insight: good.',
    'Autonomic hyperarousal: clammy palms, resting tachycardia, somatic muscle tension across neck and shoulders. No neurological deficits; no physical signs of substance ingestion.',
    '{"bp": "146/94", "hr_bpm": 102, "rr": 20, "temp_c": 36.9}'::jsonb,
    '{"toxicology_screen": "NEGATIVE_FOR_ALL_SUBSTANCES"}'::jsonb,
    'Patient has completely surrendered financial controls, online passwords, and bank cards to spouse. Attending twice-weekly individual CBT sessions focused on cognitive restructuring of gambling distortions.',
    'Maintain absolute exclusion from wagering applications; establish legal financial guardianship framework; engage in CBT for cognitive distortions regarding "chasing losses".',
    'Examines non-substance behavioral addiction mechanisms under ICD-11; evaluates Cochrane reviews on CBT cognitive restructuring, financial barrier contracts, and off-label naltrexone for gambling craving reduction.',
    TRUE
),

-- P-006 (Elena V.)
(
    'P-006',
    '2026-02-10',
    'PREPARATION',
    'Intense, rapid speech cadence; persistent sniffing with chronic rhinorrhea; frequent throat clearing; hyperarousal and exaggerated startle response; highly polished and professional demeanor.',
    'Alert and oriented x4. Speech: rapid, articulate, highly sophisticated vocabulary. Mood: tense and hyper-vigilant. Affect: controlled, brittle perfectionism. Thought process: goal-directed, highly organized. Insight: moderate. High fear of professional disbarment.',
    'Significant nasal mucosal erythema, boggy turbinates, and superficial crusting along the anterior nasal septum without perforation; resting pupillary dilation (6mm, reactive); brisk deep tendon reflexes (3+).',
    '{"bp": "144/96", "hr_bpm": 106, "rr": 18, "temp_c": 37.0}'::jsonb,
    '{"urine_tox_screen": {"cocaine_benzoylecgonine": "POSITIVE", "thc": "NEGATIVE", "opiates": "NEGATIVE", "amphetamines": "NEGATIVE"}}'::jsonb,
    'Patient is prepared to begin intensive individual psychotherapy; refuses community group therapy due to fear of encountering legal clients or peers. Open to confidential Community Reinforcement Approach.',
    'Achieve complete cocaine abstinence; establish alcohol abstinence at corporate events to eliminate cocaethylene formation and craving triggers; develop workplace boundary management.',
    'Highlights the metabolic danger of concurrent cocaine and alcohol use (cocaethylene cardiotoxicity); examines NIDA Community Reinforcement Approach (CRA) and managing addiction in high-stigma, high-performance professions.',
    TRUE
),

-- P-007 (Marcus B.)
(
    'P-007',
    '2026-01-18',
    'PREPARATION',
    'Anxious and guarded presentation; severe difficulty rising from chair due to bilateral knee crepitus; visible hyperalgesia (flinching when blood pressure cuff inflates); mild late-afternoon drowsiness.',
    'Alert and oriented x4. Speech: normal cadence and volume. Mood: anxious and weary. Affect: constricted, fatigue. Thought process: coherent, heavily centered on fear of intolerable physical pain. Insight: excellent. Judgment: intact.',
    'Bilateral knee joints: severe joint line tenderness, bony enlargement, palpable crepitus on passive range of motion, surgical scars from prior arthroscopies. Diffuse cutaneous hyperalgesia over lower extremities.',
    '{"bp": "134/84", "hr_bpm": 84, "rr": 16, "temp_c": 36.7}'::jsonb,
    '{"urine_tox_screen": {"oxycodone": "POSITIVE", "opiates_morphine": "NEGATIVE", "fentanyl": "NEGATIVE", "methadone": "NEGATIVE", "buprenorphine": "NEGATIVE"}}'::jsonb,
    'Patient is fully compliant with evaluation. Understands that his dose escalation represents tolerance and opioid-induced hyperalgesia rather than pain relief. Eager to transition to buprenorphine.',
    'Transition from high-dose oral oxycodone to transdermal or sublingual buprenorphine using low-dose overlap protocol; integrate non-pharmacological pain strategies (aquatic exercise, mindfulness).',
    'Examines the critical clinical distinction in WHO mhGAP and Cochrane reviews between physical tolerance in chronic non-cancer pain vs addiction disorder; demonstrates buprenorphine micro-dosing protocols.',
    TRUE
),

-- P-008 (Sarah H.)
(
    'P-008',
    '2026-02-12',
    'CONTEMPLATION',
    'Lethargic presentation, slurred speech cadence, delayed verbal responses, mild cognitive clouding, coarse hand tremors, emotional lability (crying when discussing animal shelter euthanasia).',
    'Alert and oriented x3 (oriented to person, place, and month; uncertain of exact date). Speech: slow, dysarthric. Mood: severely depressed and overwhelmed. Affect: labile, blunted. Insight: moderate. High fear of medical death.',
    'Coarse tremors in outstretched hands; horizontal gaze-evoked nystagmus; mild ataxia on tandem gait; healed superficial contusion on left forehead sustained during 2025 withdrawal seizure.',
    '{"bp": "154/98", "hr_bpm": 114, "rr": 20, "temp_c": 37.3}'::jsonb,
    '{"urine_tox_screen": {"benzodiazepines": "POSITIVE", "bac_g_dl": 0.08, "cannabis": "NEGATIVE", "opiates": "NEGATIVE"}}'::jsonb,
    'Critical medical risk case. CIWA-Ar score 16. History of documented withdrawal seizure makes outpatient detoxification absolutely contraindicated. Requires immediate admission to medical inpatient detoxification unit.',
    'Admit to specialized medical inpatient unit for gradual phenobarbital or long-acting benzodiazepine cross-taper; initiate trauma-focused therapy for veterinary secondary compassion fatigue post-detox.',
    'Crucial educational case demonstrating why concurrent alcohol and benzodiazepine withdrawal is life-threatening; illustrates WHO mhGAP inpatient protocols for dual GABAergic dependence and seizure prevention.',
    TRUE
),

-- P-009 (Ethan C.)
(
    'P-009',
    '2026-01-25',
    'PRECONTEMPLATION',
    'Inverted sleep cycle signs (heavy dark ocular circles, pallor, frequent yawning during morning intake), poor eye contact, slouched posture with hoodie pulled down, irritable response to clinical inquiries.',
    'Alert, oriented x4. Speech: terse, monosyllabic, low volume. Mood: irritable and bored. Affect: defensive, blunted. Thought process: linear, hyper-focused on gaming achievements and rank defense. Insight: poor. Denies addiction.',
    'Underweight (BMI 17.8); postural kyphosis; severe bilateral conjunctival injection from continuous screen glare; dry skin and calloused distal fingertips from mechanical keyboard repetitive strain. No tremors.',
    '{"bp": "118/74", "hr_bpm": 76, "rr": 14, "temp_c": 36.5}'::jsonb,
    '{"toxicology_screen": "NEGATIVE_FOR_ALL_SUBSTANCES"}'::jsonb,
    'Patient states "gaming is the only thing I am good at, and my parents don''t understand esports". Admits, however, that he feels malnourished, exhausted, and ashamed of having dropped out of college.',
    'Engage patient via Motivational Interviewing regarding values and identity; implement gradual screen reduction contract (capping gaming at 4 hours/night); establish sleep hygiene and family behavioral activation.',
    'Case P-009 illustrates ICD-11 diagnostic criteria for Gaming Disorder; contrasts ineffective punitive restrictions with evidence-based family behavioral activation and CBT for digital addictions.',
    TRUE
),

-- P-010 (Chloe N.)
(
    'P-010',
    '2026-02-08',
    'CONTEMPLATION',
    'Frequent hand-to-pocket reaching motions (subconscious search for vape device), throat clearing, persistent dry cough, restless foot tapping, heightened somatic anxiety when discussing phone calls.',
    'Alert, oriented x4. Speech: soft, mildly rapid when anxious, clear. Mood: anxious and self-conscious. Affect: constricted, nervous smile. Thought process: organized, focused on physical respiratory symptoms. Insight: good.',
    'Pharyngeal erythema with cobblestoning consistent with chronic vapor inhalation; clear breath sounds bilaterally without wheezing; resting tachycardia; fingers free of nicotine staining due to electronic vaping delivery.',
    '{"bp": "128/82", "hr_bpm": 98, "rr": 16, "temp_c": 36.8}'::jsonb,
    '{"urine_tox_screen": {"cotinine_nicotine_metabolite": "POSITIVE (>1000 ng/ml)", "thc_metabolites": "POSITIVE", "alcohol": "NEGATIVE"}}'::jsonb,
    'Patient is weary of spending $350 monthly on vape cartridges and pods, and worried about lung damage from continuous vaping. Fears, however, that without nicotine and cannabis she will not be able to handle customer service calls.',
    'Explore combination pharmacotherapy for dual-use (e.g., bupropion or varenicline for nicotine cessation); coordinate with CBT for social phobia to develop non-pharmacological anxiety management.',
    'Illustrates dual-dependence cessation challenges where cannabis and nicotine are used in a complementary neurochemical loop; reviews Cochrane guidelines on combined pharmacotherapy and behavioral therapies for dual users.',
    TRUE
);

COMMIT;
