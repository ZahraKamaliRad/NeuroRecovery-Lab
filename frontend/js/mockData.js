/**
 * NeuroRecovery Lab - Mock Data Module
 * Educational, RAG-based research assistant for psychology students.
 * All patient records are synthetic and for pedagogical purposes only.
 */

export const SYNTHETIC_PATIENTS = [
  {
    id: "P-001",
    name: "Alex M.",
    age: 42,
    gender: "Male",
    occupation: "Senior Accountant",
    addictionCategory: "Alcohol Use Disorder",
    severity: "Severe",
    briefHistory: "12-year progressive history of heavy alcohol intake; transitioned to daily morning drinking after marital divorce 2 years ago.",
    syntheticBackground: "Synthetic Case P-001. Patient lives alone in an urban apartment. No prior formal psychiatric hospitalizations. Family history indicates probable alcohol use disorder in paternal grandfather. Currently on formal HR performance review due to tremor-related errors and Monday absenteeism.",
    observedBehaviors: "Fine postural tremors in bilateral hands during morning evaluation, mild diaphoresis, guarded affect when discussing consumption volume, noticeable cognitive fatigue after 20 minutes of interview.",
    history: "Began social weekend drinking at age 21. Escalated markedly at age 35 following professional burnout and divorce. Currently reports consuming 14–18 standard units daily (predominantly vodka and high-ABV craft beer). Experiences severe morning shakes relieved only by consumption.",
    triggers: "Unstructured solitary evenings, quarterly financial reporting periods, passing former neighborhood bars on evening commute, feelings of domestic loneliness.",
    previousInterventions: "Underwent inpatient medical detox twice (2022, 2024); enrolled in outpatient CBT for 6 weeks before dropping out; tried disulfiram but discontinued due to nausea; attended 3 AA meetings but felt 'alienated by spiritual framing.'",
    progress: "Currently in the Contemplation stage (Prochaska & DiClemente). Has completed 4 days of outpatient withdrawal monitoring. Acknowledges acute liver panel elevation (AST/ALT ratio 2.1) and expresses willingness to evaluate non-stigmatizing medical options.",
    suggestedQuestions: [
      "What does the WHO mhGAP guideline recommend for managing moderate-to-severe alcohol withdrawal and relapse prevention?",
      "How do acamprosate and oral naltrexone compare in efficacy according to the Cochrane 2025 review?",
      "Which psychosocial interventions show the highest adherence rates for patients returning after previous detox dropout?"
    ]
  },
  {
    id: "P-002",
    name: "Jordan T.",
    age: 29,
    gender: "Non-binary",
    occupation: "Construction Electrician",
    addictionCategory: "Opioid Use Disorder",
    severity: "Severe (Polysubstance Fentanyl / Benzodiazepines)",
    briefHistory: "Initiated opioid use via prescription hydrocodone following a lumbar spine injury; transitioned to illicit pressed fentanyl tablets 3 years ago.",
    syntheticBackground: "Synthetic Case P-002. Lives with supportive partner. Sustained work-related lumbar disc herniation at age 24. No documented childhood trauma. High anxiety regarding physical disability and ability to perform manual trades work.",
    observedBehaviors: "Pupillary constriction, track marks on left forearm, psychomotor slowing during active use episodes, severe restlessness and autonomic agitation during initial 12-hour withdrawal assessment.",
    history: "Prescribed opioids for 9 months post-spinal surgery; experienced rapid tolerance. Turned to street-sourced counterfeit oxycodone pills (later tested positive for fentanyl and bromazolam). Experienced two non-fatal overdoses reversed with bystander naloxone in past 14 months.",
    triggers: "Chronic lower back pain exacerbations, physical labor fatigue, peer workers who also consume substances, anxiety over inability to pay mortgage.",
    previousInterventions: "Emergency department naloxone rescue x2; 7-day rapid detox in 2023 with immediate relapse on day 10; peer recovery coach engaged for 2 months.",
    progress: "Preparation stage. Partner has distributed naloxone kits at home. Patient explicitly asks for medication-assisted treatment to stabilize work capacity.",
    suggestedQuestions: [
      "What is the comparative efficacy of Opioid Agonist Maintenance Treatment (OAMT) versus detoxification alone in WHO mhGAP?",
      "How should co-occurring benzodiazepine use be managed when initiating buprenorphine or methadone?",
      "What does NIDA Principle 5 specify regarding treatment duration for chronic opioid dependency?"
    ]
  },
  {
    id: "P-003",
    name: "Maya R.",
    age: 34,
    gender: "Female",
    occupation: "Freelance Graphic Designer",
    addictionCategory: "Stimulant Use Disorder",
    severity: "Severe (Methamphetamine)",
    briefHistory: "5-year history of methamphetamine use; initially used as productivity booster for late client deadlines, now experiencing severe binge-crash cycles.",
    syntheticBackground: "Synthetic Case P-003. Single, resides in rented studio. Prior diagnosis of untreated Adult ADHD at age 20. Significant debt accumulated through missed freelance milestones. Supportive sister resides out of state.",
    observedBehaviors: "Rapid pressured speech, excoriation marks on forearms (skin picking), hypervigilance, prominent paranoia regarding digital surveillance, rapid mood fluctuations between euphoria and severe dysphoria.",
    history: "Began with non-medical prescription amphetamines in graduate school; switched to smoked crystal methamphetamine at age 29 due to cost and availability. Binge cycles last 72–96 hours followed by 48-hour exhaustion periods.",
    triggers: "Demanding freelance project deadlines, perceived creative blocks, sleep deprivation, solitary nighttime working environments.",
    previousInterventions: "One 30-day residential rehab stay in 2023; attended 4 SMART Recovery meetings; no medications prescribed specifically for stimulant cravings.",
    progress: "Ambivalent/Contemplation stage. Recently experienced acute drug-induced psychosis leading to a 24-hour crisis observation. Receptive to behavioral structure but fears losing creative energy without stimulants.",
    suggestedQuestions: [
      "What evidence exists in NIDA guidelines for pharmacological treatments in methamphetamine use disorder?",
      "How effective is Contingency Management (CM) compared to standard CBT for stimulant abstinence?",
      "How should co-occurring ADHD and trauma symptoms be staged during early stimulant withdrawal?"
    ]
  },
  {
    id: "P-004",
    name: "Liam K.",
    age: 22,
    gender: "Male",
    occupation: "Undergraduate Student (Computer Science)",
    addictionCategory: "Cannabis Use Disorder",
    severity: "Moderate-to-Severe (High-potency concentrates / Dabs)",
    briefHistory: "Daily consumption of high-potency cannabis extracts (85%+ THC) throughout undergraduate studies; presenting with amotivational syndrome and academic probation.",
    syntheticBackground: "Synthetic Case P-004. Lives in campus dormitory. Parents fund tuition and have threatened withdrawal of support if GPA drops further. History of mild generalized social anxiety.",
    observedBehaviors: "Blunted affect, delayed processing speed in verbal recall tests, bloodshot conjunctivae, irritability when unable to vape cannabis before classes, cannabis hyperemesis syndrome prodrome (morning nausea).",
    history: "Began smoking flower at age 16 socially; graduated to portable vaporizers and butane hash oil dabbing at 19. Currently uses vape cartridges continuously from waking until sleep (estimated 1g concentrate every 3 days).",
    triggers: "Academic test anxiety, social gatherings with collegiate gaming peers, boredom during evening study sessions, insomnia without cannabis.",
    previousInterventions: "Campus counseling center: attended 2 sessions of motivational interviewing; attempted self-tapering three times with relapse triggered by insomnia and night sweats.",
    progress: "Precontemplation moving into Contemplation. Minimizes dependency by stating 'cannabis is natural and non-toxic', but frustrated by memory decline and risk of academic expulsion.",
    suggestedQuestions: [
      "What does WHO mhGAP recommend for cannabis withdrawal syndrome management?",
      "Which behavioral strategies are most effective for youth and young adults with cannabis dependency?",
      "How does high-potency THC extract consumption correlate with psychiatric symptoms in recent reviews?"
    ]
  },
  {
    id: "P-005",
    name: "David S.",
    age: 48,
    gender: "Male",
    occupation: "Regional Sales Director",
    addictionCategory: "Behavioral Addiction (Problem Gambling)",
    severity: "Severe (Online Sports Betting & Casino Apps)",
    briefHistory: "Progressive 6-year escalation of smartphone-based sports gambling and digital blackjack, culminating in severe financial concealment from spouse.",
    syntheticBackground: "Synthetic Case P-005. Married with two teenage children. Upper-middle income, but has secretly depleted home equity credit line and children's college reserve funds ($180,000 net losses). No substance use history.",
    observedBehaviors: "Restless, frequent checking of sports wagering applications during meetings, profound shame and somatic signs of autonomic panic when discussing bank accounts, suicidal ideation without intent after large losses.",
    history: "Began with casual sports pools among colleagues; expanded into mobile micro-betting and in-play wagers during COVID-19 pandemic. Chasing losses became primary obsession over the last 18 months.",
    triggers: "Stressful sales quota reviews, watching live athletic events, promotional text alerts from licensed sportsbook apps, free betting credit notifications.",
    previousInterventions: "Installed self-exclusion software twice, subsequently bypassed via secondary mobile device; attended 2 Gamblers Anonymous (GA) meetings but felt uncomfortable sharing financial debt.",
    progress: "Crisis/Action stage following spousal discovery of financial defaults. Has willingly handed over financial management to spouse and requested clinical psychological evaluation.",
    suggestedQuestions: [
      "What does WHO mhGAP guidance state regarding evidence-based psychological treatments for gambling disorder?",
      "Are there pharmacological interventions supported by clinical reviews for behavioral gambling cravings?",
      "How should crisis stabilization and financial boundary contracts be integrated into CBT for gambling?"
    ]
  },
  {
    id: "P-006",
    name: "Elena V.",
    age: 38,
    gender: "Female",
    occupation: "Senior Corporate Litigator",
    addictionCategory: "Stimulant Use Disorder",
    severity: "Moderate-Severe (Cocaine)",
    briefHistory: "8-year pattern of intranasal cocaine use, originally confined to corporate weekend celebrations, now infiltrating midweek litigation preparations.",
    syntheticBackground: "Synthetic Case P-006. Highly accomplished legal professional at an international firm. Divorced, no dependents. High perfectionism, extreme workplace competitiveness, and deep fear of professional stigma.",
    observedBehaviors: "Intense focus, rapid cadence, persistent chronic rhinorrhea and nasal mucosa inflammation, marked hyperarousal, intermittent panic attacks during post-binge withdrawal.",
    history: "Initiated cocaine use during junior associate years to sustain 80-hour work weeks. Consumption escalated over past 2 years to 2–3 grams per week. Recently missed an appellate court morning filing due to post-stimulant exhaustion crash.",
    triggers: "High-stakes trial deadlines, celebratory corporate client dinners, alcohol intake (which consistently triggers cocaine cravings), perceived loss of status.",
    previousInterventions: "Private executive psychotherapy (unfocused on substance use); self-guided abstinence attempts lasting no longer than 3 weeks; refused local group therapy due to professional privacy fears.",
    progress: "Contemplation/Preparation stage. Highly motivated by threat to legal bar license. Seeks confidential, strictly evidence-based therapeutic protocol.",
    suggestedQuestions: [
      "What are the established behavioral protocols (e.g., CBT, Community Reinforcement Approach) for cocaine relapse prevention in NIDA guidelines?",
      "How does concurrent alcohol use alter cocaine toxicity and craving pathways according to research?",
      "What interventions address executive burnout without triggering stimulant cravings?"
    ]
  },
  {
    id: "P-007",
    name: "Marcus B.",
    age: 53,
    gender: "Male",
    occupation: "High School Biology Teacher",
    addictionCategory: "Opioid Use Disorder",
    severity: "Moderate (Prescription Oxycodone)",
    briefHistory: "7-year dependence on prescribed oxycodone for severe degenerative joint disease; current intake exceeds therapeutic dosing with doctor-shopping behaviors.",
    syntheticBackground: "Synthetic Case P-007. Resides with wife of 28 years. Passionate educator with exemplary teaching record. History of three knee arthroscopies. No criminal record or illicit street drug acquisition.",
    observedBehaviors: "Guarded, anxious presentation, hyperalgesia (heightened sensitivity to minor pain stimuli), mild drowsiness in late afternoons, visible agitation when discussing dose tapering.",
    history: "Initially prescribed 10mg oxycodone tid; over years tolerance prompted escalation to 80–120mg daily obtained via two distinct orthopedic prescribers. State prescription monitoring program recently flagged aberrant refills.",
    triggers: "Prolonged standing during teaching labs, weather changes exacerbating osteoarthritis, fear of unbearable physical pain, anticipation of prescription expiration.",
    previousInterventions: "Physical therapy (completed 12 weeks); trial of NSAIDs (ineffective and caused gastric irritation); physician initiated rapid taper which induced severe withdrawal and panic.",
    progress: "Preparation stage. Understands that current opioid dose is medically unsustainable and causing opioid-induced hyperalgesia. Open to buprenorphine transition under careful outpatient supervision.",
    suggestedQuestions: [
      "What do clinical guidelines recommend for transitioning patients with chronic pain from high-dose full agonist opioids to buprenorphine?",
      "How does the WHO mhGAP protocol distinguish between physical tolerance and opioid use disorder in chronic pain populations?",
      "What non-opioid multimodal pain management strategies are supported by Cochrane reviews?"
    ]
  },
  {
    id: "P-008",
    name: "Sarah H.",
    age: 31,
    gender: "Female",
    occupation: "Veterinary Surgical Nurse",
    addictionCategory: "Polysubstance (Alcohol & Benzodiazepines)",
    severity: "Severe (High-risk Withdrawal Hazard)",
    briefHistory: "Co-occurring daily white wine consumption and diverted alprazolam (Xanax) use to manage severe veterinary euthanasia compassion fatigue.",
    syntheticBackground: "Synthetic Case P-008. Lives alone with two rescue dogs. High occupational burnout and secondary traumatic stress. Family history: mother diagnosed with Major Depressive Disorder.",
    observedBehaviors: "Lethargic, slurred speech during evening triage, cognitive fuzziness, memory blackouts, severe rebound anxiety and panic when alprazolam supply drops.",
    history: "Prescribed clonazepam 5 years ago for panic disorder; began supplementing with illicitly procured alprazolam and 1–2 bottles of wine nightly for the past 24 months. Consistently combines both sedatives simultaneously.",
    triggers: "Euthanasia procedures at veterinary clinic, aggressive animal encounters, evening solitude, insomnia, intense somatic panic attacks.",
    previousInterventions: "Outpatient psychiatric consultation (discontinued when medication reconciliation flagged duplicate sedatives); 14-day abstinence attempt ended in emergency room admission for withdrawal seizure.",
    progress: "High-risk Stabilization stage. Acknowledges critical physical danger of dual GABAergic withdrawal after recent seizure. Requires medically monitored inpatient stabilization prior to psychotherapy.",
    suggestedQuestions: [
      "What are the emergency protocols in WHO mhGAP and Cochrane reviews for co-occurring alcohol and benzodiazepine withdrawal?",
      "Why is concurrent sedative-hypnotic and alcohol cessation considered life-threatening without medical supervision?",
      "What evidence-based psychosocial therapies address secondary traumatic stress in medical/veterinary professionals with addiction?"
    ]
  },
  {
    id: "P-009",
    name: "Ethan C.",
    age: 19,
    gender: "Male",
    occupation: "Supermarket Cashier / Part-time Student",
    addictionCategory: "Behavioral Addiction (Gaming Disorder)",
    severity: "Moderate-Severe (Internet Gaming Disorder)",
    briefHistory: "Spends 12–16 hours daily playing competitive multiplayer online battle arena (MOBA) games, neglecting meals, personal hygiene, and employment.",
    syntheticBackground: "Synthetic Case P-009. Resides in family home with parents. Discontinued community college classes after failing all first-semester courses. Experiences deep social anxiety in face-to-face peer contexts.",
    observedBehaviors: "Inverted sleep-wake cycle, significant weight loss, irritability and aggressive verbal outbursts when parents disconnect Wi-Fi router, poor eye contact.",
    history: "Gaming increased from recreational 2 hours/day in early teens to full nighttime immersion during senior high school. Gaming avatar status and rank have replaced real-world social identity and accomplishments.",
    triggers: "Demands from parents to seek full-time work, social gatherings, loneliness, in-game seasonal leaderboard competitions and cosmetic reward events.",
    previousInterventions: "Parents enforced device confiscation (resulted in intense domestic conflict and property damage); attended 1 session of family therapy.",
    progress: "Precontemplation to Contemplation. Enjoys online leadership role in gaming clan, but admits feeling miserable, malnourished, and terrified of adulthood responsibilities.",
    suggestedQuestions: [
      "What diagnostic criteria are specified in ICD-11 / WHO guidelines for Gaming Disorder?",
      "What psychosocial interventions have documented efficacy for adolescent and young adult internet gaming addiction?",
      "How do sleep hygiene and behavioral activation protocols integrate with CBT for digital behavioral addictions?"
    ]
  },
  {
    id: "P-010",
    name: "Chloe N.",
    age: 26,
    gender: "Female",
    occupation: "Customer Support Specialist",
    addictionCategory: "Cannabis & Nicotine Co-dependence",
    severity: "Moderate",
    briefHistory: "Continuous dual-vaping of nicotine e-cigarettes and cannabis THC distillate throughout work-from-home shifts to cope with severe phone anxiety.",
    syntheticBackground: "Synthetic Case P-010. Works remotely from a studio apartment. Diagnosis of Social Anxiety Disorder at age 18. Highly dependent on digital devices and rarely leaves apartment except for basic necessities.",
    observedBehaviors: "Vapes nicotine every 10–15 minutes, reports constant throat irritation, chronic cough, restlessness, heightened somatic anxiety when vape battery is depleted.",
    history: "Began vaping nicotine at 18 to manage college social stress; added THC cartridges at 21. Has established a conditioned feedback loop where cannabis induces grogginess countered by nicotine stimulants throughout the day.",
    triggers: "Incoming angry customer support phone calls, supervisor performance reviews, social interactions outside the apartment, waking up.",
    previousInterventions: "Tried nicotine transdermal patches (discontinued due to skin irritation and missing the oral hand-to-mouth habit); tried nicotine gum with partial reduction.",
    progress: "Contemplation stage. Experiences financial distress spending over $350 monthly on vape cartridges and pods. Wants to stop before respiratory symptoms worsen.",
    suggestedQuestions: [
      "What does the research literature say regarding dual-dependence cessation protocols for nicotine and cannabis co-users?",
      "How can CBT for social anxiety disorder be coordinated with substance cessation to prevent relapse?",
      "What evidence supports varenicline or bupropion for dual-use cessation according to clinical guidelines?"
    ]
  }
];

// Offline fallback intentionally contains no research answers or evidence.\n// Use the live API and indexed source PDFs for corpus-grounded answers.\n