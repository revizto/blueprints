<!-- GENERATED from data/*.json by the release tooling. Do not edit: change the data and re-derive. -->

# AECO Explorer — roles (personas)

19 roles. Stage marks use RIBA Plan of Work 2020 stages 0–7 (L leads, C contributes, A advises, · not typically involved) on a traditional procurement route. 'Questions to ask on your project' and 'Common pitfalls' are the Explorer's guidance; Revizto capabilities link to data/features.json.

| id | Role | Group | With Revizto | Leads at |
|---|---|---|---|---|
| `owner` | Project Owner / Client | client | Report consumer | RIBA 0–1 |
| `ownrep` | Client's Project Manager | client | Weekly reviewer | RIBA 1–6 |
| `aim` | Asset Information Manager | client | Data reviewer | RIBA 1 and 6–7 |
| `arch` | Architect | design | Reviewer and issue owner | RIBA 2–4 |
| `eng` | Engineer (Structural / Building Services) | design | Coordination participant | RIBA 4 (own systems) |
| `dm` | Design Manager (contractor-side) | design | Daily power user | RIBA 5 (earlier under design and build) |
| `qs` | Quantity Surveyor / Cost Manager | design | Reviewer and report user | RIBA 4 (tender) and 6 (final account) |
| `bim` | BIM Manager | digital | Daily power user | RIBA 2–4 |
| `im` | Information Manager | digital | Reviewer and governor | RIBA 0–1 and 6 |
| `vdc` | VDC Manager | digital | Daily power user | RIBA 5 |
| `de` | Digital Engineer | digital | Daily power user | RIBA 3–4 equivalent; handover |
| `gc` | Main Contractor / General Contractor | build | Coordination owner | RIBA 5–6 (from 4 under design and build) |
| `cm` | Construction Manager / Site Manager | build | Field user | RIBA 5 |
| `mep` | MEP / Trade Coordinator | build | Daily power user | RIBA 4–5 |
| `trade` | Trade Partner / Subcontractor | build | Field user, issue responder | RIBA 5 |
| `bc` | Building Control Officer / Building Surveyor | operate | Rarely hands-on | Regulates at RIBA 4–6 (consent, inspection, sign-off) |
| `fm` | Facilities Manager | operate | Field user, post-handover | RIBA 7 |
| `vibe` | AECO Vibe-coder / Developer | ecosystem | Builds on Revizto data (MCP and API) | No stage; builds tools teams use at RIBA 3–5 |
| `isv` | Professional Software Developer (Partner) | ecosystem | Integration builder, not a project user | Outside the project lifecycle; works at product and account level |

## Project Owner / Client (`owner`)

Commissions and funds the building, sets the brief and risk appetite, and owns the asset and its outcome.

- Also called: Client (UK/NZ/AU); Owner (US); Principal (NZ (NZS 3910 contracts)); Employer (UK (JCT/NEC contracts)); Appointing party (Global (ISO 19650)); Developer (Global)
- Usually employed by: Developer, investor, public agency or owner-occupier
- Leads at: RIBA 0–1 · With Revizto: Report consumer
- Works with: Client's Project Manager (`ownrep`), Asset Information Manager (`aim`), Quantity Surveyor / Cost Manager (`qs`), Architect (`arch`), Facilities Manager (`fm`), Main Contractor / General Contractor (`gc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Leads — Sets the business case and Client Requirements. Decides whether a building is the answer at all.
- RIBA 1 Preparation and Briefing: Leads — Approves the Project Brief, budget and procurement strategy. Appoints the client team and design team.
- RIBA 2 Concept Design: Contributes — Reviews and approves the Architectural Concept at the stage gate.
- RIBA 3 Spatial Coordination: Contributes — Signs off the Stage Report and spatially coordinated design. Takes key design and cost decisions.
- RIBA 4 Technical Design: Contributes — Enters the Building Contract on traditional routes. Under design and build, contract award often moves earlier, to Stage 2 or 3.
- RIBA 5 Manufacturing and Construction: Contributes — Funds the works and pays certified claims. Decides on instructed changes with cost or programme impact.
- RIBA 6 Handover: Contributes — Accepts the building at practical completion. Receives handover information, warranties and statutory documents.
- RIBA 7 Use: Contributes — Holds the asset and its legal duties. Day-to-day operation is usually delegated to facilities and asset teams.

**Accountable for**

- Business case and Client Requirements
- Project Brief and budget approval
- Procurement strategy and appointments
- Stage-gate sign-offs
- Funding and payment of certified claims
- Statutory owner duties for the completed building
- Long-term asset value

**Pressures**

- Cost certainty against a fixed funding envelope
- Programme slippage that delays revenue or occupation
- Late scope change from end users or tenants
- Visibility of real project status beyond curated reports
- Risk carried into operation by poor handover

**Deliverables**

- Business case
- Client Requirements
- Approved Project Brief
- Procurement strategy
- Stage-gate decisions
- Organisational and asset information requirements (with the information function)

**Where Revizto fits**

- Reports: Receives scheduled PDF or XLS reports by email, including as an external recipient, before steering groups.
- Dashboards and charts: Project and cross-project dashboards show issue status and trends without reading the model.
- Viewpoints and flythroughs: Saved viewpoints let the PM or architect show design options spatially when the owner must decide.
- Power BI connector: Portfolio owners can bring issue and clash data into their own Power BI reporting.
- Revizto MCP server: An MCP-capable AI tool can answer status questions from Revizto data, within the user's own rights.

**New in Revizto 5.18 for this role**

- Redesigned 2D navigation: Pins and markups visible on the sheet together make drawing-based decision reviews easier to follow in meetings.

**Workflow — Steering-group decision pack**

1. PM sets a project dashboard for owner-level status
2. Scheduled report emails the pack before each meeting
3. Decisions needing the owner sit under a dedicated issue type or tag
4. Options presented from saved viewpoints in the meeting
5. Decision recorded on the issue, so the history stays with it

**Questions to ask on your project**

- Which decisions are waiting on the client, and how will the owner know they are waiting?
- What does the current monthly report fail to tell the owner?
- Who will own the building's information after handover, and in which system?

**Common pitfalls**

- The owner rarely works in Revizto hands-on. Their view usually comes through the owner's project manager, BIM or information lead, or through scheduled reports.
- Owners do not certify payments. The contract administrator or certifier does; the owner pays.
- Revizto documents scheduled reports to external recipients. It does not document licence-free dashboard access, so plan owner visibility around reports.

**Country notes**

- NZ: Called the Principal under NZS 3910:2023. A Contract Administrator acts for the Principal; an Independent Certifier issues impartial decisions and certification.
- NZ: Where a building has specified systems, the BCA issues a compliance schedule with the CCC. The owner must then supply an annual Building Warrant of Fitness.
- UK: CDM 2015 places client duties on the owner from the outset. For higher-risk buildings, the Building Safety Act 2022 adds dutyholder and accountable-person obligations.
- US: Typically contracts on AIA forms. Under AIA A201 the architect usually reviews and certifies contractor payment applications.

**Qualifications and bodies**

- Global: Chartered membership (MRICS/FRICS), Royal Institution of Chartered Surveyors (RICS)
- Global: Membership, Urban Land Institute (ULI)
- NZ: Membership, Property Council New Zealand
- NZ: Membership, Property Institute of New Zealand (PINZ)
- AU: Membership, Property Council of Australia
- US: Membership, BOMA International

**Sources:** [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [New NZS3910 Contract Adopted for Auckland District Court Remediation, Crown Infrastructure Delivery (Rau Paenga), June 2024](https://www.crowninfrastructuredelivery.govt.nz/news-and-media/new-nzs3910-contract-adopted-for-auckland-district-court-remediation); [Compliance schedules, Building Performance (MBIE)](https://www.building.govt.nz/projects-and-consents/sign-off-and-maintenance/completing-your-project/compliance-schedules); [ISO 19650-1:2018 Organization and digitization of information about buildings and civil engineering works, including BIM - Information management using BIM - Part 1: Concepts and principles, ISO](https://www.iso.org/standard/68078.html); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Property Institute of New Zealand](https://propertyinstitute.nz)

## Client's Project Manager (`ownrep`)

Runs the project for the owner: budget, programme, consultants and contract, from brief to handover.

- Also called: Client PM (Global); Owner's Representative (US); Project Director (Global); Consultant Project Manager (NZ/AU); Project Manager (NEC contract role) (UK); Superintendent (AS 4000) (AU)
- Usually employed by: PM consultancy, multi-disciplinary consultancy or in-house client team
- Leads at: RIBA 1–6 · With Revizto: Weekly reviewer
- Works with: Project Owner / Client (`owner`), Architect (`arch`), Quantity Surveyor / Cost Manager (`qs`), BIM Manager (`bim`), Main Contractor / General Contractor (`gc`), Design Manager (contractor-side) (`dm`), Asset Information Manager (`aim`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Contributes — Often appointed late in Stage 0 to test options, budget and risk.
- RIBA 1 Preparation and Briefing: Leads — Builds the Project Brief, programme and procurement strategy. Assembles the consultant team.
- RIBA 2 Concept Design: Leads — Runs design reviews and the stage gate. Holds cost and programme against the brief.
- RIBA 3 Spatial Coordination: Leads — Drives stage sign-off and change control. Tracks design decisions and open coordination items.
- RIBA 4 Technical Design: Leads — Runs tender and contract award on traditional routes. Under design and build, manages the contractor's design obligations instead.
- RIBA 5 Manufacturing and Construction: Leads — Administers the contract or works alongside whoever does. Manages variations, time claims and owner reporting.
- RIBA 6 Handover: Leads — Coordinates practical completion, defects, handover information and close-out.
- RIBA 7 Use: Advises — Light touch: post-occupancy feedback and lessons learned for the owner's next project.

**Accountable for**

- Project programme and budget
- Consultant appointments and performance
- Procurement and tender process
- Change control and variation assessment
- Owner reporting and decision tracking
- Risk register
- Practical completion and close-out

**Pressures**

- Keeping the owner informed without curated, late reports
- Chasing overdue actions across many organisations
- Assessing variation and time claims on evidence
- Design decisions that stall waiting on the owner

**Deliverables**

- Project execution plan
- Programme and cost reports
- Tender report and recommendations
- Change and variation register
- Monthly owner report
- Close-out report

**Where Revizto fits**

- Dashboards and charts: Workspace dashboards show open and overdue issues by discipline or package before weekly meetings.
- Reports: Scheduled PDF or XLS reports go to the owner and steering group, including external recipients.
- Issue Workflow Automation: Rules set deadlines, assignees or priority when issues are created or updated. Needs the Manage automations right.
- Custom issue statuses, types and workflows: Custom issue types and statuses model decisions, RFIs or design queries the way the contract runs them.
- Compare sheets: Comparing sheet versions shows what changed when a variation claim cites a drawing revision.
- Users, roles and access rights: Project roles and access rights control who sees what as consultants and contractors join or leave.

**New in Revizto 5.18 for this role**

- Scaled sheet comparison: Overlay drawings issued at different scales when checking the extent of a claimed design change.
- Redesigned 2D navigation: Filter issues directly on the sheet to review one package's open items in meetings.

**Workflow — Weekly status from issue data**

1. Agree issue types, statuses and tags in the BEP
2. Automation sets deadlines and assignees on new issues
3. Project dashboard by discipline, status and overdue
4. Scheduled report goes to the owner before steering group
5. Compare sheets when a variation cites a drawing change

**Questions to ask on your project**

- How long does the monthly owner report take to build, and where does its data come from?
- How are design decisions that are waiting on the client tracked?
- What evidence is used when a variation or time claim is assessed?

**Common pitfalls**

- The client's project manager often never opens the desktop app. Workspace dashboards and scheduled reports are usually the right surface.
- Contract roles differ by form and edition. Check whether this person is also the contract administrator before assuming.
- Revizto documents email, Workspace and in-app notifications. It does not document push or mobile alerts, so don't rely on them for time-critical decisions.

**Country notes**

- NZ: Often appointed Contract Administrator under NZS 3910:2023, acting for the Principal. Certification sits with the Independent Certifier. Older 3910:2013 contracts use a single Engineer to the Contract.
- NZ: Payment claims and schedules follow the Construction Contracts Act 2002.
- UK: Under NEC4 ECC the Project Manager is a named contract role. JCT forms use a Contract Administrator, or an Employer's Agent on design and build.
- AU: Under AS 4000 the Superintendent administers the contract and certifies.
- US: Owner's Representative is an advisory role. Under AIA A201 the architect usually administers the contract.

**Qualifications and bodies**

- Global: Project Management Professional (PMP), Project Management Institute (PMI)
- Global: PRINCE2 certification, PeopleCert (AXELOS)
- UK: Chartered Project Professional (ChPP), Association for Project Management (APM)
- NZ: Membership, PMI New Zealand Chapter (PMINZ)
- NZ: Membership, Building Institute Aotearoa
- AU: Membership and certification, Australian Institute of Project Management (AIPM)

**Sources:** [Built Environment Career Streams: Consultant or Client Project Management](https://becareerstreams-nz.pages.dev/reports/becs-consultant-and-project-management.pdf); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [New NZS3910 Contract Adopted for Auckland District Court Remediation, Crown Infrastructure Delivery (Rau Paenga), June 2024](https://www.crowninfrastructuredelivery.govt.nz/news-and-media/new-nzs3910-contract-adopted-for-auckland-district-court-remediation); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [APM chartered standard](https://www.apm.org.uk/chartered-standard/); [PMI PMP certification](https://www.pmi.org/certifications/project-management-pmp)

## Asset Information Manager (`aim`)

Defines what asset information the owner needs, checks it is delivered, and keeps it usable in operation.

- Also called: Client Digital Lead (Global); Asset Information Lead (UK/AU); Information Manager (appointing party) (Global (ISO 19650)); Digital Twin Lead (Global)
- Usually employed by: Asset owner or operator, or a consultant acting for one
- Leads at: RIBA 1 and 6–7 · With Revizto: Data reviewer
- Works with: Project Owner / Client (`owner`), Client's Project Manager (`ownrep`), Information Manager (`im`), BIM Manager (`bim`), Facilities Manager (`fm`), MEP / Trade Coordinator (`mep`), Main Contractor / General Contractor (`gc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Contributes — Translates organisational information requirements (OIR) into what this asset needs.
- RIBA 1 Preparation and Briefing: Leads — Writes the asset information requirements (AIR) and feeds them into the exchange information requirements (EIR) for appointments.
- RIBA 2 Concept Design: Advises — Checks the BEP response and classification approach against the AIR.
- RIBA 3 Spatial Coordination: Advises — Spot-checks model data structure early, while fixing it is still cheap.
- RIBA 4 Technical Design: Contributes — Confirms which objects must carry which attributes, and the handover format such as COBie.
- RIBA 5 Manufacturing and Construction: Contributes — Reviews progressive asset data drops as systems are installed and commissioned.
- RIBA 6 Handover: Leads — Accepts or rejects the asset information model (AIM) at handover.
- RIBA 7 Use: Leads — Maintains the AIM under ISO 19650-3 as assets change, and links it to CAFM, CMMS or a digital twin.

**Accountable for**

- Organisational and asset information requirements (OIR, AIR)
- Information requirements in appointments (EIR)
- Asset classification and data standards
- Acceptance of handover data
- Asset information model (AIM) quality
- Integration with CAFM, CMMS and other owner systems

**Pressures**

- Handover data that arrives late, incomplete or in the wrong structure
- Delivery teams that treat asset data as a close-out task
- Many owner systems that each need the same data
- Proving value to an owner who sees data as overhead

**Deliverables**

- Asset information requirements (AIR)
- Data standard and classification
- Exchange information requirements input
- Data acceptance criteria and checks
- Accepted asset information model (AIM)

**Where Revizto fits**

- Custom Property CSV Export/Import: Export object properties, fix custom property values against the AIR outside Revizto, then re-import in bulk. Source files unchanged. Beta.
- REST API and Developer Portal: Model and object properties API can feed asset data into owner systems.
- Search sets: Search sets select objects by property, such as asset class, to spot-check data on one system at a time.
- Issue tracker: Data gaps raised as issues against the object, assigned to the party that must fix them at source.
- QR codes: QR codes for objects open them in the mobile apps, a light link between the physical asset and its record.

**New in Revizto 5.18 for this role**

- Custom Property CSV Export/Import: Bulk round-trip of custom property values is the closest Revizto feature to an asset data check. In beta.
- Sheet information aligned with Revit: Sheet numbers, titles and revisions stay aligned with Revit title blocks, including ISO 19650 drawing identification.

**Workflow — Asset data check before handover**

1. Map AIR attributes to custom properties
2. Build search sets per asset class
3. Export properties to CSV and check against the AIR
4. Re-import agreed custom values; source files stay unchanged
5. Raise issues to the delivery team for gaps that must be fixed at source
6. Pull accepted properties into owner systems via the API

**Questions to ask on your project**

- Are the Asset Information Requirements (AIR) written down today, and who wrote them?
- Which system is the master record for assets after handover?
- Where did asset data fail on the last handover?

**Common pitfalls**

- Revizto is not an asset information model, CAFM or CMMS. Use it as a review and checking surface during delivery.
- Not the same role as the delivery-side Information Manager. The Asset Information Manager sits with the owner and continues beyond handover.
- Custom Property CSV Export/Import is in beta, and during the beta it runs as a Revizto Scheduler task.

**Country notes**

- UK: ISO 19650-3 operational-phase information management is applied through the UK BIM Framework. For higher-risk buildings, the Building Safety Act 2022 golden thread raises the bar on asset information.
- US: COBie is part of the US National BIM Standard (NBIMS-US) and is a common handover format on US public projects.
- NZ: Infrastructure owners often draw on Āpōpō guidance, which combines ISO 55000 with local practice.

**Qualifications and bodies**

- Global: IAM Certificate and IAM Diploma in Asset Management, Institute of Asset Management (IAM)
- Global: ISO 19650 certification for individuals (BIP, TIM, PIM), BRE
- Global: Professional Certification – Foundation, buildingSMART International
- NZ: Membership, short courses and the Āpōpō Guide, Āpōpō (infrastructure asset management professionals)

**Sources:** [ISO 19650-3:2020 ... Part 3: Operational phase of the assets, ISO](https://www.iso.org/standard/75109.html); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [BRE ISO 19650 certification for individuals](https://bregroup.com/services/standards/information-management/iso-19650-individuals/); [IAM qualifications](https://theiam.org/professional-development/qualifications/iam-diploma/); [About Āpōpō](https://apopo.org.nz/about-us/)

## Architect (`arch`)

Leads the design and its documentation, balancing the client's brief with buildability, budget and regulation.

- Also called: Architect (Global); Lead Designer (when appointed to coordinate the design team) (UK); Architect of record (US); Architectural Technician / Technologist (documentation role in the same team) (NZ/UK)
- Usually employed by: Architecture practice (client-appointed; may be novated to contractor)
- Leads at: RIBA 2–4 · With Revizto: Reviewer and issue owner
- Works with: Project Owner / Client (`owner`), Client's Project Manager (`ownrep`), Engineer (Structural / Building Services) (`eng`), Quantity Surveyor / Cost Manager (`qs`), Design Manager (contractor-side) (`dm`), BIM Manager (`bim`), Information Manager (`im`), Building Control Officer / Building Surveyor (`bc`), Main Contractor / General Contractor (`gc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Advises — May advise the client on options, site and feasibility before any design appointment.
- RIBA 1 Preparation and Briefing: Contributes — Helps shape the Project Brief and design programme; design does not start until Stage 2.
- RIBA 2 Concept Design: Leads — Develops the Architectural Concept for client approval, aligned to the Project Brief.
- RIBA 3 Spatial Coordination: Leads — Usually Lead Designer: drives spatial coordination with engineers; planning application typically at end of stage.
- RIBA 4 Technical Design: Leads — Completes technical design and specification; reviews specialist subcontractor design. Under D&B often novated to the contractor.
- RIBA 5 Manufacturing and Construction: Contributes — Responds to site queries, reviews submittals and observes construction where appointed to do so.
- RIBA 6 Handover: Contributes — Supports defects review, handover information and feedback on project performance.
- RIBA 7 Use: ·

**Accountable for**

- Design intent and the Architectural Concept
- Coordinating design team inputs when Lead Designer
- Architectural drawings, schedules and specification
- Regulatory compliance of the architectural design
- Change control once the concept is approved
- Responses to architectural site queries

**Pressures**

- Fee and programme squeezed while design keeps changing
- Coordination gaps surface late, often on site
- Professional liability for the documents they issue
- Keeping the drawing set and model consistent across revisions

**Deliverables**

- Architectural Concept and Stage Reports
- Spatially coordinated general arrangement drawings
- Technical design drawings and details
- Specification (prescriptive or descriptive)
- Planning and building regulations application information

**Where Revizto fits**

- Local Preview: Push work-in-progress Revit views into Revizto privately to check them in context before publishing to the team.
- 2D/3D splitview: Read a plan or section beside the 3D model during design review, so 2D comments land in the right place.
- Issue tracker: Receive and respond to design queries pinned to the exact 2D or 3D location, with attachments.
- Switchback: Jump from a Revizto issue to the same view in the authoring tool to fix it at source.
- Compare sheets: Check what changed between two sheet versions before reissue.
- Viewpoints and flythroughs: Save views and flythroughs to walk the client through design decisions without opening the authoring tool.

**New in Revizto 5.18 for this role**

- Draft Mode: Prepare review markups and issues privately, then publish once checked.
- Sheet information aligned with Revit: Sheet numbers, titles and revisions stay aligned with Revit title blocks, including ISO 19650 drawing identification.
- Scaled sheet comparison: Overlay a 1:100 general arrangement on a 1:50 consultant sheet to spot mismatches.

**Workflow — Design review round (workflow, not a product feature)**

1. Publish model and sheets from the authoring tool via plug-in
2. Review sheet and model together in splitview
3. Mark up and draft issues privately, then publish
4. Assign issues to the responsible discipline with a due date
5. Fix at source via switchback and republish
6. Compare the revised sheet against the previous version

**Questions to ask on your project**

- Who runs design coordination meetings, and where do the actions end up?
- How is the change between drawing revisions checked before each issue?
- Under novation, how do design queries flow between the architect and the contractor's design manager?

**Common pitfalls**

- The architect is not always the Lead Designer, and on design and build jobs may work for the contractor after novation.
- Architects rarely run clash tests themselves; that usually sits with the BIM Manager or the contractor's VDC team.
- 'Architectural designer' is not the same as a registered architect: in New Zealand and the UK the title 'architect' is protected.

**Country notes**

- NZ: The title 'architect' is protected under the Registered Architects Act 2005; registration is through NZRAB.
- UK: Title protected under the Architects Act 1997 (ARB). CDM 2015 Principal Designer duties may sit with the architect. The Building Safety Act 2022 adds dutyholder duties and Gateway 2 approval for higher-risk buildings.
- US: Licensure is by each state board, not the AIA. Design phases are usually SD, DD, CD and CA rather than RIBA stages.
- AU: Registration is by state and territory boards. The NSW Design and Building Practitioners Act 2020 requires design compliance declarations for class 2 buildings, and, since July 2023, certain new class 3 and 9c buildings.

**Qualifications and bodies**

- NZ: Registered Architect (title 'architect' is protected), New Zealand Registered Architects Board (NZRAB)
- UK: Registered Architect, Architects Registration Board (ARB)
- US: State licensure (ARE exam, AXP experience), State licensing boards; NCARB administers ARE and AXP
- AU: Registration (Architectural Practice Examination), State/territory architects boards; AACA administers the APE
- NZ: Professional membership, Te Kāhui Whaihanga New Zealand Institute of Architects (NZIA)
- Global: Master of Architecture (typical registration route), Accredited schools of architecture

**Sources:** [BE Career Streams (Built Environment Career Streams), Construction Growth Foundation / University of Canterbury Building Innovation Partnership / Building Institute Aotearoa](https://becareerstreams-nz.pages.dev); [Built Environment Career Streams (BECS), Building Institute Aotearoa and partner organisations](https://buildinginstitute.nz/resource/file/27); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [NZRAB: use of the title 'architect'](https://www.nzrab.nz/Editable/Assets/Publications/NZRAB_Fact_Sheet_Using_the_Title_Architect.pdf); [Building Safety Act 2022](https://www.legislation.gov.uk/ukpga/2022/30/contents); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Engineer (Structural / Building Services) (`eng`)

Designs the structure or building services and signs off that the design is safe and compliant.

- Also called: Structural Engineer (Global); Building Services Engineer (UK/NZ/AU); MEP Engineer (US); Engineer of record (US/NZ); Consulting Engineer (Global)
- Usually employed by: Engineering consultancy (client-appointed; may be novated to contractor)
- Leads at: RIBA 4 (own systems) · With Revizto: Coordination participant
- Works with: Architect (`arch`), Design Manager (contractor-side) (`dm`), BIM Manager (`bim`), VDC Manager (`vdc`), MEP / Trade Coordinator (`mep`), Quantity Surveyor / Cost Manager (`qs`), Building Control Officer / Building Surveyor (`bc`), Main Contractor / General Contractor (`gc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: Advises — Advises on structural system, services strategy, site constraints and budget risks for the brief.
- RIBA 2 Concept Design: Contributes — Provides outline structural and services design to support the Architectural Concept.
- RIBA 3 Spatial Coordination: Contributes — Coordinates spatially with the architect: zones, risers, plant rooms, transfer structures.
- RIBA 4 Technical Design: Leads — Leads technical design and calculations for their own systems; reviews specialist subcontractor design. Architect usually stays Lead Designer.
- RIBA 5 Manufacturing and Construction: Contributes — Answers site queries, reviews shop drawings and carries out construction monitoring at the agreed level.
- RIBA 6 Handover: Contributes — Supports commissioning (services), close-out statements and handover information.
- RIBA 7 Use: ·

**Accountable for**

- Structural safety or services performance of the design
- Calculations and design basis
- Engineering drawings and specifications
- Coordination of their system with other disciplines
- Construction monitoring at the agreed level
- Professional sign-off of design and construction review where required

**Pressures**

- Late architectural changes ripple through calculations
- Clashes between structure and services found late
- Personal liability for signed statements
- Tight fees for construction monitoring

**Deliverables**

- Design basis and calculations
- Structural or services drawings and schedules
- Specifications and performance requirements
- Construction monitoring and site observation reports
- Commissioning input (services)

**Where Revizto fits**

- Clash automation: Run structure-versus-services clash tests, group and approve results, and sync them to issues.
- Search sets: Select beams, ducts or penetrations by property so clash tests target the right elements.
- Section box and section plane: Cut through plant rooms, ceiling voids and risers to check clearances that 2D sheets hide.
- Switchback: Open the clashing element in the authoring tool to resolve it at source.
- Syncing Navisworks clashes: If clash tests already run in Navisworks, bring the clash groups into Revizto as issues.
- Issue tracker: Track site queries and coordination actions against the location, with photos and history.

**New in Revizto 5.18 for this role**

- Faster model performance: Large federated structure and services models load faster; Revizto states four times faster than 5.17.
- Scaled sheet comparison: Overlay engineering sheets on architectural sheets drawn at a different scale to check grids and set-out.

**Workflow — Structure and services clash cycle (workflow)**

1. Publish discipline models via plug-in
2. Define search sets and run clash tests on desktop
3. Group and approve clashes, sync groups to issues
4. Assign each group to the discipline that moves
5. Resolve at source via switchback and republish
6. Rerun the scheduled test and close resolved groups

**Questions to ask on your project**

- Who runs clash detection on this project: the engineer or the contractor?
- How are structural penetrations agreed with the services team?
- How are construction monitoring observations recorded, and where do they end up?

**Common pitfalls**

- In New Zealand the design engineer does not issue the PS3; that comes from the contractor or installer.
- Many consultant engineers attend coordination but do not run clash tests themselves.
- Structural and building services engineers have very different concerns; don't treat 'engineer' as one role.

**Country notes**

- NZ: Producer statements: the engineer of record issues the PS1 (design) at consent and the PS4 (construction review) at completion. PS2 (design review) comes from an independent reviewer. PS3 (construction) comes from the contractor or installer.
- NZ: Producer statements are not mandatory under the Building Act, but BCAs routinely require them, and often expect the author to be CPEng.
- UK: Building Safety Act 2022 dutyholder regime applies to designers; higher-risk buildings need Gateway 2 approval before construction.
- US: Drawings are sealed by a licensed PE in the project's state. MEP engineers are often separate firms from the structural engineer.
- AU: Queensland requires RPEQ registration for professional engineering services. The NSW Design and Building Practitioners Act 2020 covers class 2 buildings and, since July 2023, certain new class 3 and 9c buildings.

**Qualifications and bodies**

- NZ: Chartered Professional Engineer (CPEng), Engineering New Zealand (Registration Authority under the CPEng Act 2002)
- NZ: Professional membership, Engineering New Zealand
- UK: Chartered Engineer (CEng), via a licensed institution such as IStructE or CIBSE, Engineering Council
- US: Professional Engineer (PE) licence, State licensing boards; NCEES sets the exams
- AU: Chartered Professional Engineer; RPEQ registration in Queensland, Engineers Australia; Board of Professional Engineers of Queensland
- Global: Bachelor of Engineering (Hons), accredited, Accredited engineering schools

**Sources:** [BE Career Streams (Built Environment Career Streams), Construction Growth Foundation / University of Canterbury Building Innovation Partnership / Building Institute Aotearoa](https://becareerstreams-nz.pages.dev); [Built Environment Career Streams (BECS), Building Institute Aotearoa and partner organisations](https://buildinginstitute.nz/resource/file/27); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [Producer statements, Building Performance (MBIE)](https://www.building.govt.nz/projects-and-consents/apply-for-building-consent/support-your-consent-application/producer-statements); [Engineering New Zealand: producer statements (PS1, PS2, PS4 used by engineers)](https://www.engineeringnz.org/engineer-tools/engineering-documents/producer-statements/); [ACE New Zealand (Association of Consulting and Engineering)](https://www.acenz.org.nz/); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Design Manager (contractor-side) (`dm`)

Runs the design on behalf of the contractor so information arrives buildable, coordinated and on time.

- Also called: Design Manager (UK/NZ/AU); Design Coordinator (junior or package level) (Global); Design Manager on design-build contractors (US)
- Usually employed by: Main contractor (design-and-build, ECI or two-stage tender)
- Leads at: RIBA 5 (earlier under design and build) · With Revizto: Daily power user
- Works with: Architect (`arch`), Engineer (Structural / Building Services) (`eng`), Main Contractor / General Contractor (`gc`), Construction Manager / Site Manager (`cm`), VDC Manager (`vdc`), MEP / Trade Coordinator (`mep`), Trade Partner / Subcontractor (`trade`), Quantity Surveyor / Cost Manager (`qs`), BIM Manager (`bim`), Information Manager (`im`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Contributes — Traditional: manages contractor-designed portions and specialist subcontractor design. D&B: leads technical design after novation. ECI/two-stage: often involved from Stage 2–3.
- RIBA 5 Manufacturing and Construction: Leads — Owns the design information flow on site: site queries, shop drawings, submittals and design change control.
- RIBA 6 Handover: Contributes — Collects as-built and handover information from designers and subcontractors; closes design-related defects.
- RIBA 7 Use: ·

**Accountable for**

- Design programme and information release schedule
- Managing novated consultants and subcontractor designers
- Design responsibility matrix: who designs what
- Buildability and cost input to the design
- Site query (RFI) turnaround
- Design change control against the Employer's or Principal's Requirements

**Pressures**

- Construction starts before design is complete
- Late or uncoordinated information stalls packages
- Novated designers with split loyalties
- Scope gaps between consultant and subcontractor design
- Design changes that hit cost and programme

**Deliverables**

- Design programme and information required schedule
- Design responsibility matrix
- Site query and submittal registers
- Design change register
- Coordinated information for each trade package

**Where Revizto fits**

- Custom issue statuses, types and workflows: Set up issue types such as site query, design change and submittal, each with its own status workflow.
- Stamps and stamp templates: Give site and design teams pre-categorised stamps so queries arrive consistently classified.
- Issue Workflow Automation: Set assignee, deadline or priority automatically when a query is raised or updated.
- Dashboards and charts: Track open and overdue design queries by package or discipline.
- Reports: Send scheduled PDF or XLS reports to novated designers and the client, including external recipients.
- CDE integrations: View CDE documents in Revizto and link Procore RFIs where the project runs on those platforms.

**New in Revizto 5.18 for this role**

- Sheet information aligned with Revit: Keeps sheet numbers and revisions in Revizto in line with Revit title blocks, so the set on site matches the register.
- Markups that travel: Copy a markup across sheets or projects when the same query affects repeated floors or packages.
- Draft Mode: Prepare queries and markups privately, then publish once checked.

**Workflow — Design query control from site to designer (workflow)**

1. Define issue types and workflows for each query type
2. Site team raises queries with stamps against the location
3. Automation assigns the designer and sets the due date
4. Track overdue queries on a Workspace dashboard
5. Send a scheduled report to the design team weekly
6. Close when the revised sheet is published and compared

**Questions to ask on your project**

- How are site queries tracked from raised to closed, and who chases overdue ones?
- Which designers are novated to the contractor, and how is their information release managed?
- How does the site team know the drawing in front of them is the current revision?

**Common pitfalls**

- Not the consultant's design lead: the Design Manager works for the contractor.
- On design and build jobs the Design Manager is often the heaviest day-to-day Revizto user, even when the BIM or VDC Manager administers the project.
- Under traditional procurement their role starts late; don't assume involvement in early design.

**Country notes**

- NZ: Design and build commonly uses NZS 3916:2025. There is no NZS form for ECI: it is contracted bespoke or on adapted 3916 conditions. The principal's brief is the Principal's Requirements.
- UK: D&B usually under JCT Design and Build; scope set by Employer's Requirements, with novation of the design team common. Building Safety Act 2022 makes the principal designer and principal contractor dutyholders.
- US: Common on design-build projects; titles vary between firms.

**Qualifications and bodies**

- Global: No dedicated licence; usually holds an architecture, engineering or construction degree, Varies by background
- Global: Chartered membership (MCIOB), Chartered Institute of Building (CIOB)
- NZ: Professional membership, Building Institute Aotearoa

**Sources:** [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [New standards to complement the conditions of contract range for construction, Standards New Zealand (6 November 2025)](https://www.standards.govt.nz/news-and-updates/new-standards-to-complement-the-conditions-of-contract-range-for-construction); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Quantity Surveyor / Cost Manager (`qs`)

Manages project cost from early estimate to final account, for the client or for the contractor.

- Also called: Quantity Surveyor (QS) (NZ/UK/AU); Cost Manager (UK/Global); Cost Consultant (UK); Cost Estimator (US); Construction Economist (NZ); Commercial Manager (contractor-side) (NZ/UK/AU)
- Usually employed by: Consultant QS firm (client) or contractor (contractor QS)
- Leads at: RIBA 4 (tender) and 6 (final account) · With Revizto: Reviewer and report user
- Works with: Project Owner / Client (`owner`), Client's Project Manager (`ownrep`), Architect (`arch`), Engineer (Structural / Building Services) (`eng`), Design Manager (contractor-side) (`dm`), Main Contractor / General Contractor (`gc`), Construction Manager / Site Manager (`cm`), Trade Partner / Subcontractor (`trade`), Facilities Manager (`fm`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Contributes — Gives order-of-cost advice to test whether the project is viable.
- RIBA 1 Preparation and Briefing: Contributes — Sets the budget and cost plan strategy alongside the brief.
- RIBA 2 Concept Design: Contributes — Prepares a concept estimate and tests design options against budget.
- RIBA 3 Spatial Coordination: Contributes — Updates the elemental cost plan; runs cost exercises and value engineering.
- RIBA 4 Technical Design: Leads — Pre-tender estimate, tender documents and tender analysis to reach a contract sum.
- RIBA 5 Manufacturing and Construction: Contributes — Assesses payment claims and variations; reports forecast final cost.
- RIBA 6 Handover: Leads — Agrees the final account so the building contract can close.
- RIBA 7 Use: Advises — Can support lifecycle costing, capital planning and reinstatement valuations if separately appointed.

**Accountable for**

- Cost plan and forecast final cost
- Measurement of work from drawings and models
- Tender documents and tender evaluation
- Valuing variations and assessing payment claims
- Cost reporting to the client or contractor
- Final account

**Pressures**

- Design changes that are not flagged as changes
- Pricing from information that is out of date
- Defending variation values with evidence
- Market escalation between estimate and construction

**Deliverables**

- Feasibility and stage estimates
- Elemental cost plan
- Bills of quantities or schedules of rates
- Tender report
- Cost reports and variation register
- Final account

**Where Revizto fits**

- Compare sheets: Compare sheet versions to see what changed and whether it carries cost.
- Measurements: Take lengths and areas on sheets or the model to check a quantity or value a variation.
- Issue tracker: Log scope gaps or unpriced changes against their location so designers must respond.
- Reports: Export issue data as XLS to feed the variation register or cost report.
- Power BI connector: Pull issue and Issue Diffs tables into Power BI for commercial reporting.
- REST API and Developer Portal: Feed model object properties into the QS's own estimating tools.

**New in Revizto 5.18 for this role**

- Scaled sheet comparison: Overlay drawings issued at different scales to spot scope change before pricing.
- Custom Property CSV Export/Import: Export object properties to CSV, add cost codes or package values, and re-import them as custom properties. Beta.

**Workflow — Revision cost-impact check (workflow)**

1. Compare the new sheet version with the last priced one
2. Measure changed areas or lengths on the sheet
3. Raise an issue for each change with a cost-impact tag
4. Ask the designer to confirm scope in the issue
5. Export the issues to XLS for the variation register

**Questions to ask on your project**

- How is the change between drawing revisions identified before pricing?
- Where does the evidence for a variation's value live today?
- Are quantities taken from the model, from drawings, or both?

**Common pitfalls**

- Revizto has no dedicated quantity take-off or estimating module. It documents model-based quantities from object properties and measurements on sheets; estimating happens in the QS's own tools, which can take data through the API.
- Consultant QS and contractor QS sit on opposite sides of the same claim.
- The QS assesses claims. Under NZS 3910:2023 the Independent Certifier issues the Payment Schedule; check the contract form and edition.

**Country notes**

- NZ: Payment claims run under the Construction Contracts Act 2002. Under NZS 3910:2023 the Independent Certifier receives payment claims and issues Payment Schedules as the Principal's agent, and makes impartial Decisions on valuations, Variations and extensions of time; the Contract Administrator acts for the Principal day to day. The QS typically assesses claims. Older 3910:2013 contracts use a single Engineer to the Contract.
- NZ: NZIQS publishes measurement guidance for NZ practice.
- UK: Measurement under RICS NRM; the title is often Cost Manager or Cost Consultant.
- US: Cost management is usually done by cost estimators within contractors or construction managers; the QS title is uncommon.

**Qualifications and bodies**

- NZ: Professional membership, New Zealand Institute of Quantity Surveyors (NZIQS)
- Global: MRICS / FRICS, Royal Institution of Chartered Surveyors (RICS)
- AU: Certified Quantity Surveyor, Australian Institute of Quantity Surveyors (AIQS)
- US: Certified Cost Professional (CCP), AACE International
- NZ: Bachelor of Construction (QS major) or NZ Diploma in Construction (QS), NZIQS-accredited providers

**Sources:** [BE Career Streams (Built Environment Career Streams), Construction Growth Foundation / University of Canterbury Building Innovation Partnership / Building Institute Aotearoa](https://becareerstreams-nz.pages.dev); [Built Environment Career Streams (BECS), Building Institute Aotearoa and partner organisations](https://buildinginstitute.nz/resource/file/27); [What is a QS?, New Zealand Institute of Quantity Surveyors (NZIQS)](https://nziqsmembers.memnet.com.au/What-is-a-QS); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [NZS3910:2023 – Engineer to the contract no more (NZ law firm briefing)](https://duncancotterill.com/insights/nzs39102023-independents-day-engineer-to-the-contract-no-more); [Hesketh Henry: NZS 3910:2023 summary sheet](https://www.heskethhenry.co.nz/assets/uploads/2024/04/NZS3910-2023-Hesketh-Henry-Summary-sheet.pdf)

## BIM Manager (`bim`)

Sets the modelling standards for a delivery team and runs design-stage model coordination across disciplines.

- Also called: BIM Lead (Global); Design BIM Manager (Global); BIM Coordinator (more junior rung) (Global); Digital Design Manager (UK)
- Usually employed by: Lead designer, engineering consultant or specialist BIM consultancy
- Leads at: RIBA 2–4 · With Revizto: Daily power user
- Works with: Architect (`arch`), Engineer (Structural / Building Services) (`eng`), MEP / Trade Coordinator (`mep`), Information Manager (`im`), VDC Manager (`vdc`), Design Manager (contractor-side) (`dm`), Main Contractor / General Contractor (`gc`), AECO Vibe-coder / Developer (`vibe`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: Contributes — Responds to the client's EIR with a pre-appointment BEP: BIM uses, software, model breakdown, coordination approach.
- RIBA 2 Concept Design: Leads — Finalises the BEP, sets up shared coordinates and model breakdown, starts regular model sharing into the federated environment.
- RIBA 3 Spatial Coordination: Leads — Leads spatial coordination: clash matrix, search sets, clash tests, coordination meetings and milestone reporting against the BEP.
- RIBA 4 Technical Design: Leads — Drives coordination to the LOD agreed for tender; checks drawings are cut from coordinated models. Under D&B the contractor's VDC team often takes over.
- RIBA 5 Manufacturing and Construction: Contributes — Supports the contractor's team: model handover to trades, design responses to coordination issues, model updates for change.
- RIBA 6 Handover: Contributes — Contributes design-model content to the handover information set the Information Manager assembles.
- RIBA 7 Use: ·

**Accountable for**

- BIM Execution Plan (delivery-team response to the EIR) and keeping it current
- Modelling standards: shared coordinates, model breakdown, LOD/LOI per the project matrix
- Model quality checks before models are shared
- Clash matrix, tolerances and design-stage coordination process
- Running coordination meetings and tracking issues to closure
- Coordination milestone reporting to the lead designer and PM

**Pressures**

- Disciplines sharing late or inconsistent models
- Noisy clash results that erode the team's trust in the process
- Fee and programme pressure to cut coordination short before tender
- Software and version mismatches across consultants
- Being treated as the 'software person' rather than a delivery role

**Deliverables**

- Pre- and post-appointment BEP
- LOD/LOI matrix
- Clash matrix and coordination procedure
- Federated coordination model at each milestone
- Coordination issue register and milestone reports
- Model audit feedback to discipline leads

**Where Revizto fits**

- Clash automation: Runs and groups design-stage clash tests and syncs groups to the issue tracker.
- Search sets: Shared, property-based search sets are the input to every clash test and discipline colour scheme the BIM Manager sets up.
- Stamps and stamp templates: Stamp templates give consistent, pre-categorised coordination issues across disciplines and meetings.
- Scheduler: Schedules publishing and clash runs so coordination works off current models without manual refreshes.
- Switchback: Sends the issue view back to the authoring tool so the discipline fixes it at source.
- Dashboards and charts: Workspace dashboards and charts report issue status and trends to the lead designer and PM.

**New in Revizto 5.18 for this role**

- Sheet information aligned with Revit: Sheet numbers, titles and revisions follow the Revit title block, including ISO 19650 drawing identifiers, so sheet registers stay aligned.
- Draft Mode: Prepare coordination issues privately before the meeting, then publish only what is ready.
- Custom Property CSV Export/Import: Bulk-fix custom property values in CSV to drive search sets and filters without touching source models. Beta.

**Workflow — Workflow: weekly design coordination cycle**

1. Disciplines publish models; scheduler refreshes the project
2. Run clash tests from shared search sets, grouped by level and grid
3. Sync clash groups to the issue tracker with stamps and assignees
4. Review grouped issues in the coordination meeting; agree fixes
5. Disciplines fix at source via switchback; republish
6. Report open and closed issues by discipline from Workspace dashboards

**Questions to ask on your project**

- How are search sets built and shared, and who owns them when people change?
- What does a coordination milestone report look like for the lead designer, and how long does it take to produce?
- Where do coordination issues go after the meeting, and how is the fix confirmed in the model?

**Common pitfalls**

- Not the Information Manager. The BIM Manager produces and coordinates models for a delivery team; the information management function sets and assures information requirements, the CDE and naming. One person may hold both on smaller jobs.
- Not the VDC Manager. Consultant BIM Managers coordinate design intent; contractor VDC Managers use models for constructability, sequencing and trade coordination.
- At senior level the role is mostly stakeholder management. Process and reporting matter more than software tips.

**Country notes**

- NZ: The NZ BIM Handbook (BIMinNZ) aligns with ISO 19650. There is no legislated BIM mandate; MBIE guidance expects government agencies to adopt BIM in line with the Handbook, and agencies set requirements on their own projects.
- UK: ISO 19650 is applied through the UK BIM Framework, including the UK National Annex for naming and suitability codes.
- US: No national BIM mandate. Owners set requirements; the National BIM Standard-United States (NBIMS-US) is the main reference.
- AU: State frameworks set client requirements, e.g. the Victorian Digital Asset Strategy and Transport for NSW Digital Engineering Framework.

**Qualifications and bodies**

- NZ: Graduate Certificate in Building Information Modelling (BIM), NZQF Level 7, Ara Institute of Canterbury
- Global: buildingSMART Professional Certification (Foundation; Practitioner where the local chapter offers it), buildingSMART International
- UK (recognised internationally): ISO 19650 individual certification (BIM Informed Professional, Task Information Management or Project Information Management Practitioner), BRE
- NZ: Foundation degree in architecture, engineering, QS or construction management (typical entry route), Built Environment Career Streams (BECS) guidance

**Sources:** [The New Zealand BIM Handbook 2023, BIMinNZ](https://www.biminnz.co.nz/nz-bim-handbook); [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [Built Environment Career Streams: BIM Management](https://becareerstreams-nz.pages.dev/reports/becs-bim-management.pdf); [Built Environment Career Streams, Building Institute Aotearoa and partner organisations](https://buildinginstitute.nz/resource/file/27); [ISO 19650-1:2018 Organisation and digitisation of information about buildings and civil engineering works, including BIM — Part 1: Concepts and principles](https://www.iso.org/standard/68078.html); [UK BIM Framework](https://www.ukbimframework.org/); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Ara Graduate Certificate in BIM](https://ara.ac.nz/products/programme/ch4070-stru-graduate-certificate-in-building-information-modelling-bim); [BRE ISO 19650 certification for individuals](https://bregroup.com/services/standards/information-management/iso-19650-individuals/); [buildingSMART Professional Certification](https://education.buildingsmart.org/program/)

## Information Manager (`im`)

Runs the ISO 19650 information-management function: requirements, CDE, naming, exchanges and acceptance, for appointing or lead appointed party.

- Also called: Project Information Manager (UK); Task Information Manager (task-team level) (UK); Information management function (ISO 19650 term) (Global); Client Digital Lead (Global); BIM Manager (often combined) (NZ/AU)
- Usually employed by: Client (appointing party) or its adviser; lead consultant or main contractor (lead appointed party)
- Leads at: RIBA 0–1 and 6 · With Revizto: Reviewer and governor
- Works with: Project Owner / Client (`owner`), Client's Project Manager (`ownrep`), Asset Information Manager (`aim`), BIM Manager (`bim`), VDC Manager (`vdc`), Digital Engineer (`de`), Design Manager (contractor-side) (`dm`), Facilities Manager (`fm`), AECO Vibe-coder / Developer (`vibe`), Professional Software Developer (Partner) (`isv`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Leads — Appointing-party side: sets organisational and asset information requirements (OIR, AIR), project information standard and protocol, and establishes the CDE (ISO 19650-2 §5.1).
- RIBA 1 Preparation and Briefing: Leads — Writes the EIR for tender, assesses tenderers' pre-appointment BEPs and capability, and sets information delivery milestones.
- RIBA 2 Concept Design: Contributes — Lead-appointed-party side: mobilises the CDE, tests naming and workflow, aggregates TIDPs into the MIDP.
- RIBA 3 Spatial Coordination: Contributes — Assures information exchanges: naming, metadata, suitability and revision codes, and CDE state transitions before acceptance.
- RIBA 4 Technical Design: Contributes — Controls tender and stage-gate exchanges; checks deliverables against the MIDP and EIR acceptance criteria.
- RIBA 5 Manufacturing and Construction: Contributes — Manages contractor and trade information exchanges, change control and progressive as-built information.
- RIBA 6 Handover: Leads — Leads close-out: compiles and checks the information model handed over, and its transfer into the asset information model (AIM).
- RIBA 7 Use: Advises — Advises on maintaining the AIM under ISO 19650-3 and feeding lessons into the client's OIR and AIR.

**Accountable for**

- Information requirements cascade: OIR, AIR, PIR, EIR
- Project information standard and protocol (naming, metadata, classification, suitability codes)
- CDE set-up, access and workflow states (WIP, Shared, Published, Archived)
- MIDP built from task teams' TIDPs and kept live
- Review and acceptance of information exchanges at each milestone
- Close-out information and transfer to the AIM

**Pressures**

- EIRs written without upstream OIR/AIR, so requirements lack rationale
- An MIDP drafted at kickoff that nobody maintains
- Information appearing in collaboration tools before it reaches the CDE
- Naming and metadata non-compliance found too late to fix cheaply
- Handover data that cannot be loaded into the client's asset systems

**Deliverables**

- EIR (and the appointing party's information standard and protocol)
- CDE configuration and access matrix
- MIDP (aggregated from TIDPs)
- Information exchange review and acceptance records
- Close-out information model and AIM transfer

**Where Revizto fits**

- CDE integrations: Connects Revizto to the CDE of record (Asite, Autodesk Construction Cloud, Box, Procore, SharePoint) so the team can view and cache controlled documents and import sheets from them.
- Sheet information aligned with Revit: Sheet information follows Revit title blocks, including ISO 19650 drawing identification, supporting naming checks.
- Users, roles and access rights: Project roles made of access rights and SSO let the IM enforce the agreed access matrix.
- Custom issue statuses, types and workflows: Custom issue statuses and types can mirror the project's review and acceptance steps for information exchanges.
- Reports: Scheduled PDF or XLS reports, including to external recipients, evidence review status at each milestone.
- Power BI connector: Brings issue and project tables into Power BI for cross-project information KPIs.

**New in Revizto 5.18 for this role**

- Sheet information aligned with Revit: ISO 19650 drawing identifiers from Revit title blocks carry into Revizto sheet data, reducing naming mismatches between CDE and collaboration environment.
- Custom Property CSV Export/Import: Export properties to CSV to audit metadata, correct custom property values in bulk and re-import. Source files are unchanged. Beta.

**Workflow — Workflow: information exchange review at a milestone**

1. Task team moves containers to Shared in the CDE
2. IM checks naming, metadata and suitability codes
3. Accepted models published to Revizto; related CDE documents viewable in Revizto
4. Non-compliances raised as stamped issues with a custom review status
5. Scheduled report goes to the appointing party
6. Accepted information moves to Published in the CDE

**Questions to ask on your project**

- Who holds the information management function for the appointing party, and who for the lead appointed party?
- Which system is the CDE of record, and what may enter Revizto before it is Shared there?
- How are naming and metadata checked at each exchange, and what happens to non-compliant containers?

**Common pitfalls**

- It is a function, not a job title. ISO 19650 assigns information management to the appointing party and each appointed party; it may be held by a PM, BIM Manager or adviser.
- Not the BIM Manager. The Information Manager governs requirements, the CDE, naming and acceptance; the BIM Manager produces and coordinates models to meet them.
- Revizto is not the CDE. Treat it as the collaboration environment connected to the CDE of record, never a replacement.

**Country notes**

- UK: ISO 19650 adopted as BS EN ISO 19650; the UK National Annex sets naming fields and suitability codes. The Building Safety Act 2022 'golden thread' raises information duties on higher-risk buildings in England.
- AU: VHBA (Victoria) combines EIR and PIR in one PIR document, and its 'Project Team' excludes the appointing party, unlike AS ISO 19650.
- NZ: The NZ BIM Handbook aligns with ISO 19650. There is no legislated BIM mandate; MBIE guidance expects government agencies to adopt BIM in line with the Handbook. KiwiRail publishes a Digital Engineering Framework for its own projects.

**Qualifications and bodies**

- UK (recognised internationally): ISO 19650 individual certification (BIM Informed Professional, Task Information Management or Project Information Management Practitioner), BRE
- Global: buildingSMART Professional Certification (Foundation; Practitioner where the local chapter offers it), buildingSMART International
- UK: Practitioner guidance and resources for ISO 19650 (reference, not a qualification), UK BIM Framework

**Sources:** [Digital Engineering Framework v5.0, KiwiRail (approved 15 March 2024)](https://www.kiwirail.co.nz/assets/Reports-and-PDFs/Digital-infrastructure/Digital-Engineering-Framework-v5.pdf); [ISO 19650-1:2018 Organization and digitization of information about buildings and civil engineering works, including BIM - Information management using BIM - Part 1: Concepts and principles, ISO](https://www.iso.org/standard/68078.html); [VHBA Digital Engineering Framework - Project Information Requirements v1.0, Victorian Health Building Authority (September 2024)](https://www.vhba.vic.gov.au/sites/default/files/2024-10/VHBA%20Project%20Information%20Requirements.pdf); [UK BIM Framework](https://www.ukbimframework.org/); [BRE ISO 19650 certification for individuals](https://bregroup.com/services/standards/information-management/iso-19650-individuals/); [buildingSMART Professional Certification](https://education.buildingsmart.org/program/); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## VDC Manager (`vdc`)

Contractor-side lead for using models to plan and build: constructability, trade coordination, sequencing and field information.

- Also called: VDC Manager / VDC Engineer (US); Digital Construction Manager (UK); Contractor BIM Manager (NZ/AU); Digital Delivery Manager (contractor) (Global)
- Usually employed by: Main contractor or construction manager; larger specialist trade contractors
- Leads at: RIBA 5 · With Revizto: Daily power user
- Works with: Main Contractor / General Contractor (`gc`), Construction Manager / Site Manager (`cm`), Trade Partner / Subcontractor (`trade`), MEP / Trade Coordinator (`mep`), BIM Manager (`bim`), Information Manager (`im`), Design Manager (contractor-side) (`dm`), AECO Vibe-coder / Developer (`vibe`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Advises — Traditional: supports tender with model-based constructability review and risk. Under ECI or D&B, active from Stage 3 and leading coordination at Stage 4.
- RIBA 5 Manufacturing and Construction: Leads — Leads trade coordination with subcontractor models, constructability and sequencing reviews, and pushes coordinated information to site teams.
- RIBA 6 Handover: Contributes — Contributes as-built models and site-captured issue history to the handover information set.
- RIBA 7 Use: ·

**Accountable for**

- Contractor's BEP response and digital execution on site
- Trade coordination process with subcontractor and fabrication models
- Model-based constructability and sequencing reviews
- Getting current coordinated information to site teams and devices
- Coordination sign-off before fabrication and installation
- As-built model and record information from the contractor side

**Pressures**

- Design models not built to the LOD trades need
- Installation dates driving coordination faster than models mature
- Subcontractors with uneven digital capability
- Site teams reverting to paper when devices or data lag
- Proving digital spend through less rework and fewer RFIs

**Deliverables**

- Contractor BEP / digital execution plan
- Trade coordination clash matrix and sign-off records
- Constructability and sequencing review outputs
- Field-ready viewpoints, sheets and issue sets
- As-built model contributions

**Where Revizto fits**

- Clash automation: Runs trade coordination clash tests, groups results and approves groups into issues.
- Syncing Navisworks clashes: Where trades coordinate in Navisworks, clash groups sync into Revizto issues with status mapping.
- 2D/3D splitview: Sheet and model side by side with location indicator helps site teams read coordinated intent.
- Download for field: Download projects to Revizto Site for areas without a connection.
- Revizto AR: Overlays the model on site through the camera as a visual check.
- Point clouds and reality capture: Import scans into the federation to review existing and built conditions.

**New in Revizto 5.18 for this role**

- Faster model performance: Revizto states complex models load four times faster than 5.17, which matters for large federated construction models.
- Scaled sheet comparison: Align and compare shop drawings against design sheets at different scales.
- Markups that travel: Copy markups between sheets and projects to reuse standard site instructions.

**Workflow — Workflow: pre-installation trade coordination**

1. Trades publish fabrication models by zone
2. Run trade clash tests grouped by level and grid
3. Sync groups to stamped issues assigned to each trade
4. Resolve in coordination meeting; trades republish
5. Sign off zone; share viewpoints and sheets to site
6. Site teams raise field issues on Revizto Site

**Questions to ask on your project**

- How do trade models reach the coordination environment, and how often?
- How does coordinated information reach the site team on install day?
- What evidence shows the business that coordination reduced rework or RFIs?

**Common pitfalls**

- Not the consultant BIM Manager. VDC sits with the contractor and is judged on build outcomes: programme, rework and RFIs, not design coordination alone.
- 4D sequencing is a core VDC activity, but Revizto's documented features include no 4D sequencing or programme-linking feature. Plan 4D in a dedicated tool.
- Not the Information Manager. VDC uses the information; the information management function governs its requirements, CDE and acceptance. On contractor-led jobs both may sit in one team.

**Country notes**

- US: 'VDC' is the common contractor title in North America. AGC's CM-BIM is a recognised US credential.
- UK: Contractor roles usually titled Digital Construction or Digital Delivery Manager, working within the UK BIM Framework and ISO 19650.
- NZ: Often titled BIM Manager within the contractor; coordinates under NZ BIM Handbook-aligned BEPs.

**Qualifications and bodies**

- US: CM-BIM certificate (BIM management), Associated General Contractors of America (AGC)
- Global (US-based, online): Virtual Design and Construction professional certificate, Stanford University, Center for Integrated Facility Engineering (CIFE)
- Global: buildingSMART Professional Certification (Foundation; Practitioner where the local chapter offers it), buildingSMART International
- UK (recognised internationally): ISO 19650 individual certification (BIM Informed Professional, Task Information Management or Project Information Management Practitioner), BRE

**Sources:** [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [The New Zealand BIM Handbook 2023, BIMinNZ](https://www.biminnz.co.nz/nz-bim-handbook); [AGC CM-BIM](https://www.agc.org/cm-bim); [Stanford CIFE professional VDC education](https://cife.stanford.edu/education/professional-vdc-education); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Digital Engineer (`de`)

Runs digital engineering on infrastructure programmes: requirements, spatial and asset data standards, federation and as-built data for the owner.

- Also called: Digital Engineering Manager (AU); DE Lead / DE Coordinator (AU/NZ); BIM Manager (infrastructure) (Global); Digital Delivery Lead (UK)
- Usually employed by: Infrastructure owner's DE team, engineering consultant or alliance/contractor
- Leads at: RIBA 3–4 equivalent; handover · With Revizto: Daily power user
- Works with: Project Owner / Client (`owner`), Asset Information Manager (`aim`), Engineer (Structural / Building Services) (`eng`), Information Manager (`im`), VDC Manager (`vdc`), Main Contractor / General Contractor (`gc`), Facilities Manager (`fm`), AECO Vibe-coder / Developer (`vibe`), Professional Software Developer (Partner) (`isv`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Advises — Client-side DE team advises on organisational and asset information requirements. Infrastructure clients use their own gateways; RIBA mapping is approximate.
- RIBA 1 Preparation and Briefing: Contributes — Contributes PIR/EIR content, spatial accuracy and utility quality levels, and responds with a DE execution plan (DEXP/BEP).
- RIBA 2 Concept Design: Contributes — Sets datum, naming and asset metadata rules; federates existing conditions such as survey, point clouds and utilities.
- RIBA 3 Spatial Coordination: Leads — Leads federation and coordination along the alignment, clash rules for corridor assets, and model validation at stage gates.
- RIBA 4 Technical Design: Leads — Assures design models and metadata against the asset information requirements before tender or for-construction issue.
- RIBA 5 Manufacturing and Construction: Contributes — Manages progressive as-built data drops, often monthly, and construction-phase federation.
- RIBA 6 Handover: Leads — Leads transfer of as-built models and asset data into the owner's asset information model and systems.
- RIBA 7 Use: Advises — Advises on keeping asset data current and on lessons for the next programme's requirements.

**Accountable for**

- DE execution plan (DEXP/BEP) for the programme or package
- Datum, spatial accuracy and naming rules applied across all suppliers
- Asset metadata populated to the owner's asset information requirements
- Federation strategy and stage-gate model validation
- Existing-conditions and utility data with stated quality levels
- As-built data and transfer into the AIM

**Pressures**

- Many packages and suppliers across a long programme
- Metadata loss between authoring tools, IFC and the owner's systems
- Survey and utility data of mixed accuracy and age
- Very large linear models that are hard to navigate
- Proving the value of data to engineering-led clients

**Deliverables**

- DEXP / BEP
- Federation strategy and model register
- Model validation and stage-gate reports
- Asset data schedules aligned to the AIR
- As-built federated model and asset information exchange

**Where Revizto fits**

- Linear Navigation: Navigate and section along alignments in 3D and tag issues and clashes with alignment locations.
- Authoring plug-ins: Publishes from Civil 3D and Bentley OpenRoads and OpenRail, common infrastructure authoring tools.
- Direct file import: Direct import of IFC (2x3 to 4.3) and 12d (.12dxml) for mixed-tool supplier teams.
- Point clouds and reality capture: Brings scans and reality capture into the federation for existing-conditions review.
- Stamps and stamp templates: Owner-defined stamp templates keep issue categories consistent across suppliers and packages.
- REST API and Developer Portal: Issues, clashes and object properties with coordinates for owner data pipelines.

**New in Revizto 5.18 for this role**

- Custom Property CSV Export/Import: Export object properties to CSV, fill owner custom properties such as asset codes in bulk and re-import without changing source files. Beta.
- Faster model performance: Revizto states complex models load four times faster than 5.17, relevant for long, heavy alignment federations.

**Workflow — Workflow: stage-gate model validation on an alignment**

1. Supplier models land in the CDE as Shared
2. DE team checks datum, naming and metadata
3. Validated models published to Revizto and federated
4. Review along the alignment with Linear Navigation
5. Non-compliances raised as stamped issues with alignment location
6. Accepted models move to Published in the CDE

**Questions to ask on your project**

- Which digital engineering framework or client standard governs the programme, and which version?
- How is asset metadata checked from the authoring tool through to the owner's asset system?
- How do reviewers find a location on the alignment when discussing an issue?

**Common pitfalls**

- Infrastructure digital engineering is wider than coordination: datum, survey accuracy, utility quality levels and asset data are core. It is not a clash role.
- Overlaps the Information Manager. Many digital engineering teams hold the information management function; the difference is the engineering and asset-data focus on linear assets.
- Revizto is the collaboration environment, not the CDE. ISO 19650 frameworks expect information to be shared and accepted through the CDE first.

**Country notes**

- AU: Transport for NSW's Digital Engineering Framework names a project TfNSW DE Manager as the first point of contact. VHBA and the Victorian Digital Asset Strategy set Victorian requirements.
- NZ: KiwiRail publishes a Digital Engineering Framework, aligned to ISO 19650, for its projects. Confirm the current edition and its requirements with the client.
- UK: Infrastructure owners apply ISO 19650 through the UK BIM Framework; role titles vary by client.

**Qualifications and bodies**

- UK (recognised internationally): ISO 19650 individual certification (BIM Informed Professional, Task Information Management or Project Information Management Practitioner), BRE
- Global: buildingSMART Professional Certification (Foundation; Practitioner where the local chapter offers it), buildingSMART International
- NZ: Chartered Professional Engineer (CPEng), where held; not required for the DE role, Engineering New Zealand
- AU: Chartered Professional Engineer (CPEng), where held, Engineers Australia
- UK: Chartered Engineer (CEng), where held, Engineering Council

**Sources:** [Digital infrastructure (Digital Engineering), KiwiRail](https://www.kiwirail.co.nz/access-and-requirements/digital-engineering/); [Digital Engineering Framework, Victorian Health Building Authority](https://www.vhba.vic.gov.au/resources/digital-engineering-framework); [TfNSW Digital Engineering Framework v4.0](https://www.transport.nsw.gov.au/system/files/media/documents/2022/Digital-Engineering-Framework-v4.0.pdf); [TfNSW Digital Engineering Standard Part 1 v4.1](https://www.transport.nsw.gov.au/system/files/media/documents/2022/Digital-Engineering-Standard-Part-1-concepts-and-principles-v4.1.pdf); [ISO 19650-1:2018 Organisation and digitisation of information about buildings and civil engineering works, including BIM — Part 1: Concepts and principles](https://www.iso.org/standard/68078.html); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Main Contractor / General Contractor (`gc`)

The firm contracted to build the project. Runs the site, the programme, the subcontractors and the commercial position.

- Also called: Main Contractor (NZ); Main Contractor (UK); Head Contractor (AU); Head Contractor (NZ); General Contractor (GC) (US); Principal Contractor (statutory CDM 2015 duty-holder) (UK)
- Usually employed by: Construction company, contracted to the client
- Leads at: RIBA 5–6 (from 4 under design and build) · With Revizto: Coordination owner
- Works with: Project Owner / Client (`owner`), Client's Project Manager (`ownrep`), Design Manager (contractor-side) (`dm`), Quantity Surveyor / Cost Manager (`qs`), Construction Manager / Site Manager (`cm`), MEP / Trade Coordinator (`mep`), Trade Partner / Subcontractor (`trade`), VDC Manager (`vdc`), BIM Manager (`bim`), Architect (`arch`), Engineer (Structural / Building Services) (`eng`), Building Control Officer / Building Surveyor (`bc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Contributes — Traditional: tenders, signs the Building Contract, then coordinates specialist subcontractor design. Design and build or ECI: appointed earlier and may lead Stage 4.
- RIBA 5 Manufacturing and Construction: Leads — Leads construction: programme, site logistics, subcontractor coordination, site queries (RFIs), quality inspection and commissioning.
- RIBA 6 Handover: Leads — Leads handover and defects rectification, compiles handover information, and closes out the Building Contract with the contract administrator.
- RIBA 7 Use: ·

**Accountable for**

- Delivering the works to contract scope, time and cost
- Construction programme and sequencing across all trades
- Procuring and managing subcontractors and their packages
- Site health and safety management and subcontractor H&S coordination
- Quality management, hold points and inspection records
- Variations, claims and progress payment applications
- Handover information and defects close-out

**Pressures**

- Programme slip from late or unresolved design information
- Margin risk from variations and building to superseded drawings
- Coordinating many subcontractors working in the same space
- Rework found late, at install or at handover
- Evidencing quality and completion to the client and the certifier

**Deliverables**

- Construction programme
- Site-specific safety plan
- Subcontract packages and trade coordination
- Site queries / RFIs and responses log
- Quality records and inspection evidence
- Handover information and defects list

**Where Revizto fits**

- Issue tracker: One tracked register for site queries, coordination items and defects, pinned to 3D or 2D locations with site photos, filterable by tag and location.
- Clash automation: Contractor-run clash testing on desktop to clear trade coordination before installation; clash groups sync into the issue tracker.
- Compare sheets: Compare sheet versions on desktop or tablet before releasing a package, to see what changed between revisions.
- Dashboards and charts: Workspace dashboards chart issue status by trade or zone for weekly progress and subcontractor meetings.
- Reports: Scheduled PDF or XLS reports to the client team and subcontractors, including external recipients.
- CDE integrations: Link Procore RFIs and view documents from the project CDE in Revizto, so Revizto supports the contractor's document system rather than replacing it.

**New in Revizto 5.18 for this role**

- Draft Mode: Prepare review comments privately before the meeting, then publish only agreed items as tracked issues.
- Scaled sheet comparison: Overlay drawings at different scales, such as a subcontractor shop drawing against the design sheet.

**Workflow — Weekly subcontractor coordination meeting (workflow)**

1. Filter open issues by trade and zone
2. Walk each item in the federated model or on the sheet
3. Assign owner, due date and status in the meeting
4. Raise site queries to the design team where design input is needed
5. Issue the dashboard report to attendees after the meeting

**Questions to ask on your project**

- Where does the site query and RFI log live, and who keeps it current?
- How is it checked that subcontractors are working to the current drawing revision?
- What is reported to the client each month, and how long does it take to compile?

**Common pitfalls**

- The main contractor is an organisation, not one user. Decisions about tools usually sit with a Project Director or Digital/VDC lead; daily users are site and coordination staff.
- Revizto is not the contractor's document control system or CDE. It works alongside Procore, Autodesk Construction Cloud, Asite or SharePoint, not in place of them.
- Under traditional procurement the main contractor is not on the project before Stage 4, so design-stage workflows rarely involve them.

**Country notes**

- NZ: HSWA 2015: the head contractor is a PCBU and typically takes the principal contractor role in practice (SSSP, inductions, subcontractor H&S coordination), though NZ has no identical statutory role.
- NZ: Common contract forms: NZS 3910:2023 (traditional) and NZS 3916:2025 (design and construct). NZS 3910:2023 replaced the Engineer to the Contract with a Contract Administrator and an Independent Certifier. Payment claims run under the Construction Contracts Act 2002.
- UK: CDM 2015: on projects with more than one contractor, the client must appoint a Principal Contractor to plan, manage, monitor and coordinate construction-phase health and safety.
- US: 'General Contractor' is the usual term. Contractor licensing is set by each state. 'Construction Manager' can also mean a CM-at-risk or agency CM firm, a different contract model.

**Qualifications and bodies**

- NZ: New Zealand Diploma in Construction (Level 6), Construction Management strand (NZQA qualification 2420), NZQA
- NZ: Professional membership (pathway to Chartered Building Professional), Building Institute Aotearoa (The New Zealand Institute of Building)
- Global: Chartered Member (MCIOB), Chartered Institute of Building (CIOB)
- AU: Membership (MAIB/FAIB), Australian Institute of Building (AIB)
- US: Certified Construction Manager (CCM), Construction Management Association of America (CMAA)
- NZ: Site Safe Site Safety Card (formerly Site Safe Passport). Not a legal requirement, but many principal contractors and employers require it for site access, Site Safe

**Sources:** [Built Environment Career Streams: Construction Management](https://becareerstreams-nz.pages.dev/reports/becs-construction-management.pdf); [Built Environment Career Streams (BECS)](https://buildinginstitute.nz/resource/file/27); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [Working with other businesses (also called overlapping duties), WorkSafe New Zealand position statement](https://www.worksafe.govt.nz/laws-and-regulations/operational-policy-framework/worksafe-positions/overlapping-duties-position/); [New standards to complement the conditions of contract range for construction, Standards New Zealand (6 November 2025)](https://www.standards.govt.nz/news-and-updates/new-standards-to-complement-the-conditions-of-contract-range-for-construction); [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [Site Safe: Site Safety Card (checked 2026-10-19)](https://www.sitesafe.org.nz/training/site-safety-card/); [HSE: Principal contractors under CDM 2015](https://www.hse.gov.uk/construction/cdm/2015/principal-contractors.htm); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Revizto Help Centre: Managing CDE integrations](https://help.revizto.com/hc/en-us/articles/4415779193871-Managing-CDE-integrations); [Revizto Help Centre: Chart and dashboard based reports](https://help.revizto.com/hc/en-us/articles/4410235485199-Managing-chart-and-dashboard-based-reports); [Revizto 5.18 release blog](https://revizto.com/resources/blog/draft-first-decide-later-revizto-5-18)

## Construction Manager / Site Manager (`cm`)

Runs the site day to day: trades, safety, quality, sequencing and progress against programme.

- Also called: Site Manager (NZ); Site Manager (UK); Site Manager (AU); Superintendent (US); Foreman (more junior, trade-level coordination) (NZ); Construction Manager (UK)
- Usually employed by: Main contractor (or a specialist contractor)
- Leads at: RIBA 5 · With Revizto: Field user
- Works with: Main Contractor / General Contractor (`gc`), Trade Partner / Subcontractor (`trade`), MEP / Trade Coordinator (`mep`), Quantity Surveyor / Cost Manager (`qs`), Building Control Officer / Building Surveyor (`bc`), Engineer (Structural / Building Services) (`eng`), Architect (`arch`), VDC Manager (`vdc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Contributes — Joins once the contract is let or in pre-construction: buildability input, site logistics and the construction sequence.
- RIBA 5 Manufacturing and Construction: Leads — Leads site operations: inductions, toolbox talks, daily coordination, inspections, hold points and the site diary.
- RIBA 6 Handover: Contributes — Runs defects rectification and site close-out while the project manager closes the contract.
- RIBA 7 Use: ·

**Accountable for**

- Daily site operations and trade sequencing
- Site health and safety: inductions, permits to work, site inspections
- Quality checks, hold points and inspection readiness
- Making sure trades work to the current drawing revision
- Progress tracking against the construction programme
- Site diary and daily records
- Defects lists and rectification

**Pressures**

- Trades building to superseded information
- Interface clashes found at install between trades
- Unanswered site queries holding up work fronts
- Keeping records current while running the site
- No or poor connectivity in basements and plant rooms

**Deliverables**

- Daily coordination and lookahead plan
- Site diary and progress records
- Site observations and non-conformances
- Inspection and hold point records
- Defects list

**Where Revizto fits**

- Issue tracker: Log observations, non-conformances and defects on site against model or sheet locations, with photos, in any Revizto app including Revizto Site.
- Sheets and 2D markups: Open current sheets and markups on site in the mobile apps to brief trades from the published set.
- Download for field: Download projects to Revizto Site to keep working in areas with no connection.
- 2D/3D splitview: Sheet and 3D model side by side, with a location indicator, to orient on site.
- Stamps and stamp templates: Raise consistent, pre-categorised defects from stamp templates.
- QR codes: QR codes on rooms or objects open the linked issue or object in the mobile apps.

**New in Revizto 5.18 for this role**

- Markups that travel: Copy a markup between sheets, for example the same note across repeated floor plates.
- Redesigned 2D navigation: Redesigned 2D navigation: issues filtered on the sheet, with pins and markups visible together.

**Workflow — Site walk and defect capture (workflow)**

1. Download the project to the device before the walk
2. Raise issues or stamps at each location with photos
3. Assign to the responsible subcontractor with a due date
4. Subcontractor fixes and attaches completion evidence
5. Site manager verifies on site and closes

**Questions to ask on your project**

- How are site walks recorded, and how long until the record reaches the subcontractor?
- How is a trade confirmed to be on the current revision before they start?
- Where is connectivity lost on site, and what do people do then?

**Common pitfalls**

- Not the same person as the contractor's project manager. The site manager is the field user; the PM or Project Director usually approves spend.
- Revizto doesn't document push notifications, voice-to-text or GPS-based sheet selection, so don't plan site processes around them.
- Revizto AR is a visual aid in Revizto Site, not a precise set-out or inspection tool.

**Country notes**

- NZ: On residential restricted building work, an LBP must carry out or supervise the work and provide a Record of Work. The LBP Site licence covers coordination, oversight and management of building work; it does not let the holder supervise restricted building work or issue a Record of Work.
- NZ: Site Safe's Site Safety Card replaced the Site Safe Passport. No law mandates it, but many principal contractors and employers require it for site access.
- UK: CDM 2015 construction-phase duties sit with the Principal Contractor, usually carried out on site by the site manager. SMSTS is the common site-manager safety course.
- US: 'Superintendent' is the usual title for the site lead. OSHA 30 is common for supervisors but is a completion card, not a certification.

**Qualifications and bodies**

- NZ: New Zealand Diploma in Construction (Level 6), Construction Management strand (NZQA qualification 2420), NZQA
- NZ: Licensed Building Practitioner (LBP), Site licence class; restricted building work applies to residential buildings, Building Practitioners Board (MBIE)
- NZ: Site Safe Site Safety Card (formerly Site Safe Passport). Not a legal requirement, but many principal contractors and employers require it for site access, Site Safe
- NZ: ConstructSafe Foundation Health & Safety Assessment (supervisor and specialist assessments also available), CHASNZ
- UK: Site Management Safety Training Scheme (SMSTS), five-year certificate, CITB
- US: OSHA Outreach 10-hour or 30-hour Construction card (a completion card, not a certification; some states and employers require it), US Department of Labor, OSHA
- AU: General Construction Induction Card (White Card), State WHS regulators, e.g. SafeWork NSW

**Sources:** [Built Environment Career Streams: Construction Management](https://becareerstreams-nz.pages.dev/reports/becs-construction-management.pdf); [Built Environment Career Streams (BECS)](https://buildinginstitute.nz/resource/file/27); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [Working with other businesses (also called overlapping duties), WorkSafe New Zealand position statement](https://www.worksafe.govt.nz/laws-and-regulations/operational-policy-framework/worksafe-positions/overlapping-duties-position/); [Building Act 2004 (2004 No 72), New Zealand Legislation, Parliamentary Counsel Office](https://www.legislation.govt.nz/act/public/2004/72/en/latest); [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [Site Safe: Site Safety Card (checked 2026-10-19)](https://www.sitesafe.org.nz/training/site-safety-card/); [HSE: Principal contractors under CDM 2015](https://www.hse.gov.uk/construction/cdm/2015/principal-contractors.htm); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Revizto Help Centre: Revizto mobile apps](https://help.revizto.com/hc/en-us/articles/13338537854479-Revizto-mobile-apps); [Revizto Help Centre: Revizto AR with Revizto Site](https://help.revizto.com/hc/en-us/articles/11035718281999-Revizto-AR-with-Revizto-Site); [Revizto Help Centre: Generating QR codes](https://help.revizto.com/hc/en-us/articles/10450205127311-Generating-QR-codes); [Revizto 5.18 release blog](https://revizto.com/resources/blog/draft-first-decide-later-revizto-5-18)

## MEP / Trade Coordinator (`mep`)

Coordinates mechanical, electrical, plumbing and fire models between trades until they are clash-free and ready for fabrication.

- Also called: Services Coordinator (NZ); Building Services Coordinator (UK); Services Coordinator (AU); MEP Coordinator / Detailer (US); VDC Coordinator (MEP) (US)
- Usually employed by: MEP subcontractor or main contractor; sometimes an MEP consultant
- Leads at: RIBA 4–5 · With Revizto: Daily power user
- Works with: Main Contractor / General Contractor (`gc`), Trade Partner / Subcontractor (`trade`), VDC Manager (`vdc`), BIM Manager (`bim`), Engineer (Structural / Building Services) (`eng`), Design Manager (contractor-side) (`dm`), Construction Manager / Site Manager (`cm`), Information Manager (`im`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Leads — Leads trade model coordination of specialist subcontractor design. Under ECI or design-assist, starts at Stage 3.
- RIBA 5 Manufacturing and Construction: Leads — Keeps coordination ahead of installation: fabrication-ready models, resolving site queries, and updating models for change.
- RIBA 6 Handover: Contributes — Contributes as-built model updates and asset information for handover.
- RIBA 7 Use: ·

**Accountable for**

- Trade model coordination across mechanical, electrical, plumbing and fire services
- Clash tests, clash grouping and resolution tracking
- Coordinated, fabrication-ready trade models (LOD 350 is typical for coordination)
- Clearance and access zones for installation and maintenance
- Penetration and builder's work coordination with structure
- Coordination meeting actions and close-out
- Model updates for change and as-built

**Pressures**

- Late or changing design information feeding the trade models
- Noisy clash results that hide the clashes that matter
- Fabrication deadlines that need sign-off before coordination is finished
- Trades not acting on issues that only describe the problem
- Version control across many trade models

**Deliverables**

- Coordinated trade models
- Clash test set and clash matrix
- Coordination issues with measured resolutions
- Penetration and builder's work set
- Fabrication and shop drawing models
- Coordination status reports

**Where Revizto fits**

- Clash automation: Run, group and approve clash tests by system, synced to the issue tracker.
- Search sets: Property-based search sets by system classification drive meaningful clash tests and views. Navisworks search sets can be imported.
- Scheduler: Schedule publishing and clash runs so results are current for each coordination meeting.
- Switchback: Send the issue view back to Revit or other authoring tools to fix at source.
- Authoring plug-ins: Publish trade models from Revit, Navisworks, AutoCAD or Fabrication CADmep into one federated model.
- Measurements: Measure clearances and add the required move to the issue, so the trade can act without re-measuring.

**New in Revizto 5.18 for this role**

- Custom Property CSV Export/Import: Bulk-update custom properties, such as coordination status per element, outside Revizto and re-import them without changing source files. Beta.
- Faster model performance: Revizto states complex models load four times faster than in 5.17, which matters for large federated MEP models.

**Workflow — Clash-to-resolution cycle (workflow)**

1. Publish updated trade models on schedule
2. Run clash tests by system and zone
3. Group, triage and approve clash groups into issues
4. Measure and state the resolution in each issue
5. Trade fixes in the authoring tool via Switchback
6. Re-run and close resolved groups

**Questions to ask on your project**

- How are clash tests set up: by category or by system?
- How long between finding a clash and the trade fixing it in their model?
- When does a zone count as coordinated enough to release for fabrication?

**Common pitfalls**

- Not the same as the consultant BIM Manager. This role sits on the contractor side and is measured on fabrication and install dates.
- Clash automation runs on desktop only, so plan clash work there rather than on a tablet or in Revizto Site.
- Revizto supports a Navisworks workflow too, so an existing Navisworks process does not have to be replaced.

**Country notes**

- UK: ISO 19650 and the UK BIM Framework set information requirements. The coordinator usually works for an appointed party (the trade) under the lead appointed party.
- US: MEP coordination is often run by the GC's VDC team, with trade detailers producing fabrication models (BIMForum LOD Specification is the common reference).

**Qualifications and bodies**

- Global: Autodesk Certified Professional in Revit for Mechanical Design, Autodesk
- Global: Professional Certification (openBIM), buildingSMART International
- UK: Membership (building services engineering), CIBSE
- US: Membership (HVAC&R), ASHRAE
- NZ: Site Safe Site Safety Card (formerly Site Safe Passport). Not a legal requirement, but many principal contractors and employers require it for site access, Site Safe

**Sources:** [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); [Revizto: Collaborative clash automation](https://revizto.com/product/collaborative-clash-automation); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Revizto Help Centre: Managing search sets](https://help.revizto.com/hc/en-us/articles/4408527077007-Managing-search-sets); [Revizto Help Centre: Revizto scheduler](https://help.revizto.com/hc/en-us/articles/10932191616143-Revizto-scheduler); [Revizto Help Centre: Switchback](https://help.revizto.com/hc/en-us/articles/4402131772559-Switchback-for-design-review); [Revizto 5.18 release blog](https://revizto.com/resources/blog/draft-first-decide-later-revizto-5-18)

## Trade Partner / Subcontractor (`trade`)

Specialist firm that designs, supplies or installs one package of work under the main contractor.

- Also called: Subcontractor (NZ); Specialist Subcontractor (UK); Subcontractor (AU); Trade Contractor (US); Trade Partner (NZ)
- Usually employed by: Specialist trade firm, subcontracted to the main contractor
- Leads at: RIBA 5 · With Revizto: Field user, issue responder
- Works with: Main Contractor / General Contractor (`gc`), Construction Manager / Site Manager (`cm`), MEP / Trade Coordinator (`mep`), VDC Manager (`vdc`), Engineer (Structural / Building Services) (`eng`), Building Control Officer / Building Surveyor (`bc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: Contributes — Specialist design, shop drawings and coordination for performance-specified packages such as MEP or façade. Under ECI or design-assist, may start at Stage 3.
- RIBA 5 Manufacturing and Construction: Leads — Leads installation of its package: set-out, install, self-checks, hold points and responding to assigned issues.
- RIBA 6 Handover: Contributes — Rectifies defects, commissions its systems, and provides warranties, producer statements (NZ) and O&M information.
- RIBA 7 Use: ·

**Accountable for**

- Installing the package to drawings, specification and programme
- Coordinating interfaces with adjacent trades
- Specialist design and shop drawings where the package is performance-specified
- Own workers' health and safety and compliance with site rules
- Quality self-checks and calling hold points
- Responding to and closing assigned issues and defects
- Licensed-trade sign-off and handover documents

**Pressures**

- Getting spatial context for a problem before arriving on site
- Working to superseded information
- Disputes over who caused a clash or defect
- Evidencing completed work for payment claims
- Thin margins: rework comes straight off the bottom line

**Deliverables**

- Shop drawings and trade models
- Installed and commissioned works
- Completion and inspection evidence
- Producer statements (NZ, e.g. PS3) and licensed-trade certificates
- O&M information and warranties

**Where Revizto fits**

- Issue tracker: Receive assigned issues with location, photos and markups; respond and attach completion photos from any Revizto app, including Revizto Site.
- Viewpoints and flythroughs: Open a shared viewpoint to see the problem in 3D before going to site.
- Sheets and 2D markups: View current sheets and markups for the package on a phone or tablet.
- Revizto AR: Overlay the model on site through the phone camera to visualise what goes where.
- Download for field: Work offline in Revizto Site in plant rooms and basements.

**New in Revizto 5.18 for this role**

- Draft Mode: Draft issues privately, then publish only what is ready to the main contractor.
- Sheet information aligned with Revit: Sheet numbers and revisions match the Revit title block, so trades can see they have the right revision.

**Workflow — Respond to an assigned issue (workflow)**

1. Receive the issue by email notification
2. Open the location, viewpoint and markups
3. Fix on site or in the trade model
4. Attach completion photos and change the status
5. Main contractor verifies and closes

**Questions to ask on your project**

- How does the main contractor send coordination issues and defects to the trade?
- How is a completed and inspected work area proven when a payment claim is disputed?
- Who in the trade firm models or details, and who is only on the tools?

**Common pitfalls**

- Many trade users are invited into a project by the main contractor rather than holding their own licences. Large MEP trades are the exception.
- Most trade users work on phones. Clash automation and compare sheets are not in Revizto Site, and Revizto documents Draft Mode for desktop and tablet only.
- 'Trade partner' covers firms from a two-person crew to a national MEP contractor. Establish size and modelling capability early.

**Country notes**

- NZ: Restricted building work on residential buildings must be done or supervised by an LBP. Electrical work is regulated by the EWRB; plumbing, gasfitting and drainlaying by the PGDB.
- NZ: Site Safe's Site Safety Card (formerly Passport) is not legally mandatory, but many principal contractors require it. Installers often provide PS3 construction producer statements, which BCAs routinely request.
- UK: CSCS cards are widely required for site access by UK contractors. Under CDM 2015, each contractor plans and manages its own work and cooperates with the Principal Contractor.
- AU: A General Construction Induction (White Card) is required for construction work. Trade licensing varies by state.
- US: Trade licensing (electrical, plumbing, mechanical) is set by states and sometimes cities. OSHA 10 or 30 cards are common but are not certifications.

**Qualifications and bodies**

- NZ: Licensed Building Practitioner (LBP), trade classes such as Carpentry, Roofing, Foundations, Building Practitioners Board (MBIE)
- NZ: Registered and licensed Electrician, Electrical Workers Registration Board (EWRB)
- NZ: Registered or Certifying Plumber, Gasfitter or Drainlayer, Plumbers, Gasfitters and Drainlayers Board (PGDB)
- NZ: Site Safe Site Safety Card (formerly Site Safe Passport). Not a legal requirement, but many principal contractors and employers require it for site access, Site Safe
- NZ: ConstructSafe Foundation Health & Safety Assessment (supervisor and specialist assessments also available), CHASNZ
- UK: CSCS card (card type depends on qualification; PQP card for CIOB members), CSCS
- AU: General Construction Induction Card (White Card), State WHS regulators, e.g. SafeWork NSW
- US: OSHA Outreach 10-hour or 30-hour Construction card (a completion card, not a certification; some states and employers require it), US Department of Labor, OSHA

**Sources:** [RIBA Plan of Work, Royal Institute of British Architects](https://www.riba.org/work/insights-and-resources/riba-plan-of-work/); [Working with other businesses (also called overlapping duties), WorkSafe New Zealand position statement](https://www.worksafe.govt.nz/laws-and-regulations/operational-policy-framework/worksafe-positions/overlapping-duties-position/); [Building Act 2004 (2004 No 72), New Zealand Legislation, Parliamentary Counsel Office](https://www.legislation.govt.nz/act/public/2004/72/en/latest); [BEP Addendum - Digital Coordination Framework, Revizto SA](https://help.revizto.com/hc/en-us/article_attachments/17021307319567); [Site Safe: Site Safety Card (checked 2026-10-19)](https://www.sitesafe.org.nz/training/site-safety-card/); [PGDB](https://www.pgdb.co.nz); [EWRB](https://www.ewrb.govt.nz); [LBP scheme](https://www.lbp.govt.nz); [HSE: Principal contractors under CDM 2015](https://www.hse.gov.uk/construction/cdm/2015/principal-contractors.htm); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [Revizto Help Centre: Revizto mobile apps](https://help.revizto.com/hc/en-us/articles/13338537854479-Revizto-mobile-apps); [Revizto Help Centre: Revizto AR with Revizto Site](https://help.revizto.com/hc/en-us/articles/11035718281999-Revizto-AR-with-Revizto-Site); [Revizto 5.18 release blog](https://revizto.com/resources/blog/draft-first-decide-later-revizto-5-18)

## Building Control Officer / Building Surveyor (`bc`)

The regulator. Checks building work against the building code: assesses applications, inspects work and certifies completion.

- Also called: Building Control Officer (BCO) (NZ); Registered Building Inspector (UK (England and Wales)); Building Surveyor / Building Certifier (AU); Building Official / Plans Examiner / Building Inspector (US)
- Usually employed by: Council or local authority, national regulator, or private certifier
- Leads at: Regulates at RIBA 4–6 (consent, inspection, sign-off) · With Revizto: Rarely hands-on
- Works with: Architect (`arch`), Engineer (Structural / Building Services) (`eng`), Design Manager (contractor-side) (`dm`), Main Contractor / General Contractor (`gc`), Construction Manager / Site Manager (`cm`), Project Owner / Client (`owner`), Facilities Manager (`fm`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: Advises — Pre-application meetings on complex or non-standard designs, such as fire strategy or alternative solutions.
- RIBA 4 Technical Design: Advises — Assesses the building application against the code. Issues information requests, then grants approval with conditions and inspections.
- RIBA 5 Manufacturing and Construction: Advises — Carries out statutory inspections at agreed hold points. Can stop or require correction of non-compliant work.
- RIBA 6 Handover: Advises — Reviews completion evidence and issues the completion certificate. Under design and build, staged approvals often run through Stages 4–6.
- RIBA 7 Use: ·

**Accountable for**

- Independent assessment of compliance with the building code
- Building approvals and their conditions
- Statutory inspections
- Completion certification
- Enforcement of non-compliant work
- Decision records that stand up to legal challenge

**Pressures**

- Statutory decision timeframes
- Incomplete or inconsistent applications
- Personal and organisational liability
- Workload and staff shortages
- Code changes and alternative solutions needing judgement

**Deliverables**

- Information requests
- Building approval with conditions
- Inspection records and notices
- Completion certificate
- Enforcement notices where needed

**Where Revizto fits**

- Issue tracker: Project teams can log approval conditions and inspection hold points as issues. The officer sees the outputs, not the tool.
- Custom issue statuses, types and workflows: A custom issue type with its own statuses can mirror the approval and inspection sequence the team must clear.
- Reports: PDF with issues gives the team a clean record of responses and evidence to submit.
- Compare sheets: Designers compare sheet versions to confirm a re-submission addresses the officer's earlier information request.
- Viewpoints and flythroughs: Saved viewpoints and sections help explain complex fire separations or egress routes in pre-application meetings.

**New in Revizto 5.18 for this role**

- Scaled sheet comparison: Designers can overlay re-issued drawings at a different scale when checking changes against the approved set.

**Workflow — Approval conditions and hold points (project-team workflow)**

1. Create an issue type for approval conditions and inspection hold points
2. Tag each item by level, zone or room
3. Attach the evidence: photos, producer statements, test results
4. Export a PDF report with issues for the submission
5. Close each item when the regulator accepts it

**Questions to ask on your project**

- (For project teams) How are consent conditions and inspection hold points tracked?
- (For project teams) Where do the regulator's information requests land, and who answers them?
- (For regulators) What makes a submission easy to assess first time?

**Common pitfalls**

- Regulators run their own consenting and inspection systems and rarely work in a project's tools.
- No source supports Revizto records satisfying regulatory evidence requirements. Don't rely on them for that without the regulator's agreement.
- Planning (land use and resource consent) is a different profession and process from building control.

**Country notes**

- NZ: Building consent authorities (BCAs) are accredited by IANZ (appointed by MBIE) and registered by MBIE. They grant consents, inspect, and issue the Code Compliance Certificate (CCC).
- NZ: The BCA has 20 working days to decide a consent and to issue a CCC, with the clock paused for information requests. It can issue a Notice to Fix under s164.
- NZ: The BCA issues the compliance schedule with the CCC. Resource consent under the RMA (being replaced by new planning legislation) is a separate planning process.
- UK: Since April 2024, building inspectors in England must register with the Building Safety Regulator, and in Wales with the Welsh Ministers. Higher inspector classes need an approved competency assessment.
- AU: Building surveyor registration is state-based. AIBS accreditation is recognised as a registration pathway in some states, including Victoria and Western Australia.
- US: Building officials enforce the codes their local jurisdiction adopts, often ICC I-Codes. Licensing rules vary by state.

**Qualifications and bodies**

- NZ: Technical qualification required under regulation 18 (e.g. NZ Diploma in Building Surveying, Level 6), plus BCA competency assessment, MBIE (BCA accreditation regulations)
- NZ: Membership, Building Officials Institute of New Zealand (BOINZ)
- UK: Registered Building Inspector (classes 1–4), Building Safety Regulator
- UK: RBI competency assessment (one of the approved schemes), Chartered Association of Building Engineers (CABE)
- AU: National Accreditation Scheme, Australian Institute of Building Surveyors (AIBS)
- US: Certifications for building officials, inspectors and plans examiners, International Code Council (ICC)

**Sources:** [Built Environment Career Streams: Building Compliance and Control](https://becareerstreams-nz.pages.dev/reports/becs-bldg-compliance.pdf); [Roles and responsibilities of BCAs and TAs, Building Performance (MBIE)](https://www.building.govt.nz/getting-started/how-the-building-system-protects-you/roles-and-responsibilities-of-councils); [MBIE: Regulation 18 technical qualifications](https://www.building.govt.nz/building-officials/bca-accreditation/detailed-regulatory-guidance/18-appropriate-technical-qualifications); [GOV.UK: Registered building inspectors](https://www.gov.uk/guidance/registered-building-inspectors); [Victorian BPC: building surveyor registration](https://www.bpc.vic.gov.au/building-surveyors/registration-and-renewals/surveyor-registrations); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Facilities Manager (`fm`)

Keeps the building running day to day: maintenance, contractors, statutory checks, safety and occupant service.

- Also called: Facility Manager (US); Building Manager (NZ/AU); Workplace / Facilities Manager (UK); Estates Manager (UK)
- Usually employed by: Owner-occupier, property manager or FM service provider
- Leads at: RIBA 7 · With Revizto: Field user, post-handover
- Works with: Project Owner / Client (`owner`), Asset Information Manager (`aim`), MEP / Trade Coordinator (`mep`), Main Contractor / General Contractor (`gc`), Trade Partner / Subcontractor (`trade`), Building Control Officer / Building Surveyor (`bc`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: Advises — Feeds back what worked and failed in existing buildings.
- RIBA 1 Preparation and Briefing: Advises — Sets maintenance, access and operating needs in the brief. A Soft Landings or Plan for Use champion helps here.
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: Advises — Reviews plant locations, access and replacement routes.
- RIBA 4 Technical Design: Advises — Checks maintainability and the handover information the specification asks for.
- RIBA 5 Manufacturing and Construction: Advises — Witnesses commissioning near the end of the stage, ideally with the people who will operate the systems.
- RIBA 6 Handover: Contributes — Takes over the building: O&M information, training, warranties and defects tracking.
- RIBA 7 Use: Leads — Runs planned and reactive maintenance, statutory checks and contractor management for the life of the building.

**Accountable for**

- Planned and reactive maintenance
- Statutory compliance of building systems
- Contractor management and permits to work
- Health and safety in the operating building
- Occupant service and space
- Operating budget

**Pressures**

- Poor or late handover information
- Locating concealed services and plant
- Proving statutory compliance at audit
- Reactive work crowding out planned maintenance
- Tight operating budgets

**Deliverables**

- Planned maintenance programme
- Statutory compliance register
- Contractor work orders and records
- Defects tracking through the defects period
- Operations reports to the owner

**Where Revizto fits**

- Issue tracker: Defects and maintenance items logged against a 3D or sheet location with photos, on any Revizto app.
- QR codes: QR stickers on plant open the object or issue in the mobile apps.
- Download for field: Download a project to Revizto Site for plant rooms without signal.
- Section box and section plane: Section plane on Site, or section box on desktop and tablet, to find services hidden in ceilings and risers.
- Revizto AR: Revizto Site AR overlays the model on the space. A visual aid, not a precise inspection tool.
- REST API and Developer Portal: An integration can read issue and object data into a CMMS or CAFM, avoiding double entry.

**New in Revizto 5.18 for this role**

- Custom Property CSV Export/Import: Bulk-update custom properties, such as maintenance zone or contract, so search sets and filters reflect how FM works. Beta.

**Workflow — Defects period tracking after handover**

1. Owner keeps the as-built Revizto project and its issue history
2. FM logs defects on Revizto Site with photo and location
3. Contractor assigned; automation sets the deadline
4. Contractor fixes and attaches completion evidence
5. FM verifies on site and closes the issue
6. Report of open and closed defects at the end of the period

**Questions to ask on your project**

- What was received at handover on the last building, and what was actually used?
- How are concealed services found before invasive work?
- Which system is the maintenance master record, and should data be pushed into it?

**Common pitfalls**

- Revizto is not a CMMS or CAFM. It complements them during handover and the defects period.
- Facilities teams can only use Revizto after handover if the owner keeps the project and licences. Confirm that early.
- Asset information strategy belongs to the Asset Information Manager, not the Facilities Manager.

**Country notes**

- NZ: Specified systems are listed on the compliance schedule. IQPs inspect them; the owner or their agent signs the annual BWoF and displays it in the building.
- UK: Under the Regulatory Reform (Fire Safety) Order 2005, a responsible person must manage fire safety. FM often carries this on the owner's behalf.
- AU: Essential safety measures reporting is state-based, for example annual fire safety statements in NSW.

**Qualifications and bodies**

- Global: Certified Facility Manager (CFM), IFMA
- UK: Membership grades and qualifications (Award to Extended Diploma), Institute of Workplace and Facilities Management (IWFM)
- NZ: Membership, Facilities Management Association of New Zealand (FMANZ)
- AU: Membership and professional development, Facility Management Association of Australia (FMA)

**Sources:** [Built Environment Career Streams: Building Operations and Management](https://becareerstreams-nz.pages.dev/reports/becs-bldg-operations-and-management.pdf); [Managing your BWoF (for buildings with specified systems), Building Performance (MBIE)](https://www.building.govt.nz/managing-buildings/managing-your-bwof); [RIBA Plan of Work 2020 Overview, Royal Institute of British Architects](https://www.riba.org/media/syneeeto/2020ribaplanofworkoverviewpdf.pdf); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json); [IFMA CFM](https://www.ifma.org/credentials/certified-facility-manager-cfm/); [IWFM membership](https://www.iwfm.org.uk/membership)

## AECO Vibe-coder / Developer (`vibe`)

A practitioner inside an AECO firm, not a trained developer, who uses AI coding tools and the MCP server to build their own scripts, dashboards and small apps on project data.

- Also called: Design Technologist / Computational Designer (Global); BIM or VDC Manager who codes (Global); Digital Practice / Innovation Lead (UK/AU/NZ); Citizen developer (IT governance term) (Global)
- Usually employed by: Customer firm: architect, engineer, contractor or owner, usually inside the BIM/VDC, digital practice or innovation team
- Leads at: No stage; builds tools teams use at RIBA 3–5 · With Revizto: Builds on Revizto data (MCP and API)
- Works with: BIM Manager (`bim`), VDC Manager (`vdc`), Digital Engineer (`de`), Information Manager (`im`), Professional Software Developer (Partner) (`isv`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: ·
- RIBA 2 Concept Design: Advises — Prototypes tools early: model-checking scripts, property templates and simple dashboards the team will need once coordination starts.
- RIBA 3 Spatial Coordination: Contributes — Builds and runs tools on live coordination data: issue and clash summaries, overdue lists, meeting briefs drafted by an AI tool through the MCP server.
- RIBA 4 Technical Design: Contributes — Automates checks against the level of information need (property completeness, naming) and reporting for milestone reviews.
- RIBA 5 Manufacturing and Construction: Contributes — Builds field and progress views for the contractor team and connects issue data to the firm's own reporting.
- RIBA 6 Handover: Advises — Scripts extraction and checks of handover data before it moves to the owner's systems.
- RIBA 7 Use: Advises — Advises the owner or FM team on reusing project tools and data in operation; rarely retained after handover.

**Accountable for**

- Small internal tools that save the team time: scripts, dashboards, briefs, add-ins
- Getting the right project data out of Revizto and other platforms without manual exports
- Checking that AI-generated code and answers are right before the team relies on them
- Keeping tools inside the firm's IT, security and data-handling rules
- Documenting tools so they survive the person who built them

**Pressures**

- No formal development training, so testing, security and maintenance are learnt the hard way
- IT and security teams wary of 'shadow' tools and personal API connections
- Tools that work on one project break when data, naming or APIs change
- Billable project work comes first; tool-building is squeezed into the gaps
- AI answers that look confident but are wrong, with the builder accountable for them

**Deliverables**

- Scripts and add-ins (Python, Dynamo, Grasshopper, pyRevit)
- MCP-powered prompts, briefs and agent workflows
- Dashboards and reports on issue, clash and property data
- Small internal web apps
- Notes or a README so others can run and maintain the tool

**Where Revizto fits**

- Revizto MCP server: The fastest route in: point an MCP-capable AI tool at Revizto and ask questions of issues and clashes in plain language, with the user's own rights.
- REST API and Developer Portal: When a prompt is not enough: scripts and apps read issues, clashes and object properties, registered as an OAuth app in the Developer Portal.
- Issue Workflow Automation: Check here before writing code: trigger, condition and action rules on issues may already do the job without a script.
- Power BI connector: First-party route to issue and clash tables for reporting; often replaces a hand-built export script.
- Dashboards and charts: Built-in charts and cross-project dashboards to check a home-made tool's numbers against.
- Stamps and stamp templates: Consistent stamps and stamp templates make issue data queryable; ad-hoc categories make every script harder.

**New in Revizto 5.18 for this role**

- Custom Property CSV Export/Import: Bulk-update custom property values through a CSV round trip without touching source files: a no-code alternative to scripting property writes. Beta.
- Sheet information aligned with Revit: Sheet numbers, titles and revisions stay aligned with Revit title blocks, so the sheet data a script reads matches the drawing register.

**Workflow — Workflow: an AI-drafted weekly coordination brief**

1. Account admin enables API access and activates the Revizto MCP Server app in the Developer Portal
2. Vibe-coder connects their firm-approved AI tool to the MCP server
3. Prompts for open issues by stamp, assignee and due date across the project
4. Checks the counts against the project dashboard before trusting them
5. Saves the prompt or script so the brief can be rerun each week
6. Shares the brief; issue owners still act in Revizto

**Questions to ask on your project**

- What has already been built on project data, and with which tools?
- Which AI tools has IT approved, and who controls API access in the Revizto account?
- What would the team stop doing by hand if issue and clash data were one prompt away?
- Who looks after a tool once its builder moves to the next project?

**Common pitfalls**

- Not a software vendor. They build for their own firm; if they start selling the tool, they become the Partner persona.
- Often the same person as the BIM or VDC Manager wearing a second hat.
- AI-generated code is often insecure: Veracode's 2025 study found security flaws in about 45% of AI-generated code samples. Have code reviewed and signed off by IT; the MCP server does not make that unnecessary.
- Integrations act with the authorising user's rights. A tool built on a power user's account can see more than the people it is shared with.
- API and Power BI access depend on your Revizto plan. Check the feature card and confirm with your Revizto account team before building on them.
- Revizto does not document an in-product AI assistant. The MCP server is how your own AI tools reach Revizto data.

**Country notes**

- Global: Andrej Karpathy coined 'vibe coding' in February 2025; in strict use it means accepting AI-written code without reviewing it. Many AECO users now use it loosely for any AI-assisted building.
- EU/UK: Issue records hold personal data (names, emails, comments). Moving them into an AI tool or a new app is processing under GDPR / UK GDPR, so the firm's data-protection rules apply.
- NZ/AU: The same applies under the NZ Privacy Act 2020 and the Australian Privacy Act 1988. Public-sector clients may also restrict which AI tools can touch project data.

**Qualifications and bodies**

- Global: No formal credential is typical; most are self-taught through visual scripting, then Python, then AI coding tools, None
- Global: API Essentials course (free), Revizto Academy
- Global: PCEP – Certified Entry-Level Python Programmer, where held, Python Institute (OpenEDG)

**Sources:** [Stantec: 2026 AEC trends, AI in architecture with vibe coding](https://www.stantec.com/en/ideas/topic/buildings/2026-aec-trends-part-2-ai-in-architecture-vibe-coding-real-time-analysis-data); [OpenSSF glossary: vibe coding](https://glossary.openssf.org/vibe-coding/); [engineering.com: the role of a computational designer in AEC](https://www.engineering.com/?p=45175); [Veracode press release: 2025 GenAI Code Security Report (30 Jul 2025)](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/); [Revizto blog: Revizto opens the data layer (23 Jul 2026)](https://revizto.com/resources/blog/new-api-endpoints-mcp-server); [Revizto API Terms of Use](https://revizto.com/legal/api-terms); [Revizto API, Revizto](https://revizto.com/product/api); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)

## Professional Software Developer (Partner) (`isv`)

A trained software engineer at a technology vendor (ISV) or systems integrator who builds and maintains integrations, connectors and apps on the Revizto API and MCP server for many customers.

- Also called: Integration / Partner Engineer (ISV) (Global); Solutions Architect (systems integrator) (Global); AEC technology consultant / developer (Global); Technology partner (vendor programme term) (Global)
- Usually employed by: Software vendor (reality capture, progress tracking, data, cost or FM platforms), systems integrator or AEC technology consultancy
- Leads at: Outside the project lifecycle; works at product and account level · With Revizto: Integration builder, not a project user
- Works with: AECO Vibe-coder / Developer (`vibe`), Information Manager (`im`), Digital Engineer (`de`), Asset Information Manager (`aim`), BIM Manager (`bim`)

**Across the lifecycle**

- RIBA 0 Strategic Definition: ·
- RIBA 1 Preparation and Briefing: Advises — Systems integrators advise programme and digital leads on how the project's tool stack connects before appointments are made.
- RIBA 2 Concept Design: ·
- RIBA 3 Spatial Coordination: ·
- RIBA 4 Technical Design: ·
- RIBA 5 Manufacturing and Construction: ·
- RIBA 6 Handover: Advises — Integrators and FM-platform vendors are engaged to move as-built and asset data from the coordination environment into the owner's systems.
- RIBA 7 Use: ·

**Accountable for**

- Building and maintaining the integration across Revizto releases and API changes
- Secure authentication and token handling for every customer that connects
- Mapping Revizto issues, clashes and object properties to their own product's data model
- Respecting customer permissions, data residency and the Revizto API Terms
- Support, documentation and onboarding for joint customers
- Deciding what to integrate next, judged by customer demand

**Pressures**

- Every platform has its own auth, rate limits and data model; each integration is a maintenance commitment
- Customer security reviews asking about OAuth, scopes, data storage and incident handling
- API coverage gaps that block the workflow the customer actually wants
- Breaking changes with little notice, and no sandbox that matches production data
- Proving to their own leadership that a Revizto integration wins or keeps customers

**Deliverables**

- Production integration or connector, with versioned releases
- OAuth app registration and security documentation
- Data mapping specification between Revizto and their product
- Customer-facing setup guide and support process
- Joint marketing or listing material where a partnership exists

**Where Revizto fits**

- REST API and Developer Portal: The core surface: issues and clashes with history and coordinates, model and object properties, 2D and 3D metadata and user management, with apps registered in the Developer Portal over OAuth 2.0.
- Users, roles and access rights: Integrations see only what the authorising user can see, so project roles and access rights shape what a partner app returns.
- Revizto MCP server: A Revizto-managed MCP server already exists; partners building AI agents can connect to it rather than wrapping the API themselves.
- CDE integrations: Revizto already ships first-party CDE connectors; know them before building an overlapping one.
- Authoring plug-ins: Authoring plug-ins already publish from many design tools; partners usually add value downstream of publishing, not by duplicating it.
- Direct file import: Direct import of IFC, FBX, OBJ, RVM, 12d and point clouds is an alternative path for partners whose product outputs geometry.

**New in Revizto 5.18 for this role**

- Sheet information aligned with Revit: Sheet numbers and revisions now match Revit title blocks, so 2D metadata read through the API lines up with the customer's drawing register.
- Custom Property CSV Export/Import: Customers can now bulk-fill their own custom property values. Confirm in the developer docs whether the object properties API returns them before relying on it. Beta.

**Workflow — Workflow: shipping an OAuth integration to a joint customer**

1. Register the app in the Developer Portal with OAuth 2.0 and a redirect URI
2. Customer account admin enables the app for their account
3. A user authorises it; the app gets only that user's rights
4. Read issues, clashes and object properties into the partner platform
5. Map Revizto IDs and coordinates to the partner's own objects
6. Track Developer Portal updates and retest after each Revizto release

**Questions to ask on your project**

- Which of the partner's customers are asking for the integration, and what workflow do they want to stop doing by hand?
- Is the integration still on access codes, or registered in the Developer Portal with OAuth 2.0?
- Which Revizto data is needed that the API does not expose today?
- How are API changes tracked, and how quickly can a fix ship?

**Common pitfalls**

- Not a project role. A partner integration reaches project teams through the tools they already use.
- The Revizto API Terms let developers commercialise their own applications, but not resell the API or build a competing product. Take partnership questions to Revizto.
- API coverage, write-back and roadmap dates change. Check the developer documentation before committing to them.
- Older integrations used copy-pasted access codes; new integrations should use the Developer Portal and OAuth apps.

**Country notes**

- Global: The Revizto API Terms are governed by Swiss law, and developers must notify Revizto within 24 hours of a security incident affecting the API or its data.
- EU/UK: A partner that stores customer project data is usually a processor under GDPR / UK GDPR and needs a data processing agreement with the customer.
- Global: Comparable platforms set expectations: Autodesk runs a paid developer network (ADN), and Procore requires partner review and contracting, at least one beta customer and app validation before a Marketplace listing.

**Qualifications and bodies**

- Global: Computer science or software engineering degree, or equivalent professional experience, Universities and industry (ACM curricula as reference)
- Global: Autodesk Developer Network (ADN) membership, where the vendor also builds on Autodesk, Autodesk
- Global: buildingSMART software certification (IFC), for products that exchange IFC, buildingSMART International
- Global: ISO/IEC 27001 certification or a SOC 2 report (held by the organisation, not the individual); often asked for in security reviews, ISO / AICPA

**Sources:** [Revizto Help Centre: Revizto developer portal](https://help.revizto.com/hc/en-us/articles/16924350271119-Revizto-developer-portal); [Revizto API Terms of Use](https://revizto.com/legal/api-terms); [Revizto: Integrations (partner list and partnership enquiry)](https://revizto.com/product/integrations); [Revizto blog: Revizto opens the data layer (23 Jul 2026)](https://revizto.com/resources/blog/new-api-endpoints-mcp-server); [Autodesk Developer Network membership](https://aps.autodesk.com/developer/overview/autodesk-developer-network-membership); [Procore developers: Marketplace requirements](https://procore.github.io/documentation/marketplace-requirements); [buildingSMART software certification](https://www.buildingsmart.org/compliance/software-certification/); [Anthropic: donating MCP and establishing the Agentic AI Foundation (9 Dec 2025)](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation); Revizto feature table (features.json in this skill; each feature links its Revizto source) (features.json)
