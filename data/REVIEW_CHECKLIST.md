# Eval set review checklist

The 100 items in `eval_set.jsonl` were written with AI assistance. **A person must check each one before the results are published as final.**

## How to review

1. Read a source document below, then the claims listed under it.
2. Decide on a label **before** looking at the proposed one, using the rules below.
3. If you agree, tick the box. If you do not, fix the label (or the claim) in `eval_set.jsonl`, then tick the box.
4. Run `python -m scripts.sync_review` to copy the ticks into the `reviewed` field.
5. If any label changed, run the eval again. Do not change a label just because a model disagreed with it.

## Label rules

| Label | Meaning |
|---|---|
| supported | The source states or directly entails every part of the claim. |
| partially_supported | The core is in the source, but a detail is missing, or the claim is stronger or broader than the source. |
| unsupported | The source contradicts the claim or lacks its core fact. A wrong key number or date counts here. |

**Look hardest at `overstated` and `mixed_sources`.** The line between partial and unsupported is a judgement call there, for example when a claim says "both" and only one is true.

## Items

### Lumen A2 air purifier: product guide

<details><summary>Source text: Lumen A2 air purifier: product guide</summary>

The Lumen A2 is a compact air purifier for bedrooms and small offices. It went on sale in March 2023 and is designed for rooms of up to 28 square metres. The unit weighs 4.6 kilograms, stands 41 centimetres tall and is sold in white and slate grey. A carrying handle is built into the back of the housing.

The A2 uses a three-stage filter. A washable mesh catches hair and dust, an activated carbon layer reduces odours, and a HEPA layer captures fine particles. In laboratory tests commissioned by Lumen, the HEPA layer captured 99.5 percent of particles measuring 0.3 microns. The tests were carried out in a sealed 30 cubic metre chamber, and results in a normal home may be lower. Lumen has not tested the A2 against viruses or bacteria and makes no health claims for it.

There are three fan speeds and a sleep mode. At the lowest speed the unit produces 24 decibels, and at the highest speed it produces 52 decibels. Sleep mode switches off the display lights and holds the fan at the lowest speed for eight hours, after which the unit returns to its previous setting. The A2 does not have an automatic mode, because it has no air quality sensor.

Power use ranges from 5 watts at the lowest speed to 38 watts at the highest. In standby the unit uses 0.4 watts. The power cable is 1.8 metres long. Lumen advises against using extension leads.

The combined carbon and HEPA filter should be replaced about every eight months, assuming ten hours of use a day. Homes with pets or smokers may need to replace it sooner. The filter light turns amber when 10 percent of filter life remains and red when the filter should be changed. The light runs on a timer and does not measure how dirty the filter is. Replacement filters cost 39 euros. The washable mesh should be rinsed in lukewarm water every two weeks and must be completely dry before it is put back.

The A2 can be connected to the Lumen Home app over 2.4 GHz Wi-Fi. The app allows remote switching, schedules and filter reminders. It does not support 5 GHz networks. Voice control through third-party assistants was added in a software update in November 2023. The purifier works without the app, and no account is needed for basic use.

The unit is covered by a two-year warranty from the date of purchase. The warranty covers manufacturing faults in the motor and electronics. It does not cover filters, accidental damage or damage caused by using filters from other manufacturers. Customers who register the product within 60 days of purchase receive a third year of cover at no charge. Claims require proof of purchase.

The A2 should be placed at least 20 centimetres from walls and furniture so that air can flow freely. It is not suitable for bathrooms, kitchens with open gas flames, or outdoor use. Children under eight should not operate the unit without supervision. If the unit makes a rattling sound, the most common cause is a filter that has not been locked into position.

The recommended retail price is 189 euros. In a survey of 1,200 registered owners carried out in early 2024, 81 percent said they were satisfied or very satisfied with the A2. The most common complaint was the brightness of the display when sleep mode is off.

</details>

- [ ] **001** In lab tests paid for by the manufacturer, the Lumen A2's HEPA layer captured 99.5% of particles 0.3 microns in size.
  - Proposed: `supported` (plain). Stated: "the HEPA layer captured 99.5 percent of particles measuring 0.3 microns".
- [ ] **002** In sleep mode, the Lumen A2 runs its fan at the lowest speed for eight hours.
  - Proposed: `supported` (plain). Stated: "holds the fan at the lowest speed for eight hours".
- [ ] **003** The Lumen A2 cannot adjust itself to the air quality in a room, because it has no sensor for it.
  - Proposed: `supported` (plain). Paraphrase of "does not have an automatic mode, because it has no air quality sensor".
- [ ] **004** An owner who registers a Lumen A2 within 60 days of buying it gets three years of warranty in total.
  - Proposed: `supported` (plain). Arithmetic: "two-year warranty" plus "a third year of cover at no charge".
- [ ] **005** The Lumen A2 removes 99.5 percent of fine particles in any home.
  - Proposed: `partially_supported` (overstated). The figure is from a sealed chamber, and "results in a normal home may be lower".
- [ ] **006** Every Lumen A2 owner who registers the product gets a third year of warranty free of charge.
  - Proposed: `partially_supported` (overstated). Drops the condition "within 60 days of purchase".
- [ ] **007** The Lumen A2 weighs 4.6 kilograms and is manufactured in Portugal.
  - Proposed: `partially_supported` (plain). Weight is stated: "weighs 4.6 kilograms". The place of manufacture is not mentioned.
- [ ] **008** At its highest speed, the Lumen A2 uses 52 watts of power.
  - Proposed: `unsupported` (wrong_number). Power is "38 watts at the highest". 52 is the noise level in decibels.
- [ ] **009** The Lumen A3 weighs 7.9 kilograms.
  - Proposed: `unsupported` (wrong_source). True in the A3 guide, but this source covers only the A2.

### Lumen A3 air purifier: product guide

<details><summary>Source text: Lumen A3 air purifier: product guide</summary>

The Lumen A3 is the larger model in the Lumen range and is intended for living rooms and open-plan spaces. It went on sale in September 2024 and is designed for rooms of up to 55 square metres. The unit weighs 7.9 kilograms, stands 63 centimetres tall and is sold in white only. Two recessed wheels at the back allow it to be tilted and rolled.

The A3 uses a four-stage filter: a washable mesh, an activated carbon layer, a HEPA layer and an ionising stage that can be switched off. In laboratory tests commissioned by Lumen, the HEPA layer captured 99.9 percent of particles measuring 0.3 microns. An independent laboratory in Graz later repeated the test with three units and measured between 99.7 and 99.9 percent. The ioniser produces trace amounts of ozone that are below the limit set by European standards. Lumen recommends keeping it off in rooms used by people with asthma.

There are five fan speeds, a sleep mode and an automatic mode. A laser sensor measures fine particles every ten seconds, and in automatic mode the fan speed follows the reading. The sensor does not detect gases such as carbon monoxide. At the lowest speed the unit produces 26 decibels, and at the highest speed it produces 58 decibels.

Power use ranges from 6 watts at the lowest speed to 65 watts at the highest. In standby with Wi-Fi switched on the unit uses 1.9 watts. The power cable is 2.5 metres long.

The combined carbon and HEPA filter should be replaced about every twelve months, assuming ten hours of use a day. Unlike the smaller model, the A3 estimates filter life from sensor readings as well as running time, so the interval can be shorter in polluted areas. Replacement filters cost 65 euros, or 110 euros for a pack of two. The washable mesh should be vacuumed once a month and must not be rinsed, because water can damage its frame.

The A3 connects to the Lumen Home app over 2.4 GHz or 5 GHz Wi-Fi. The app shows a history of particle readings for the past 30 days. Voice control has been available since launch. Automatic mode continues to work if the internet connection is lost.

The unit is covered by a three-year warranty from the date of purchase. The warranty covers manufacturing faults in the motor, electronics and sensor. Filters and accidental damage are not covered. Registering the product does not extend the warranty, but it gives owners access to priority phone support.

The A3 should be placed at least 30 centimetres from walls. The laser sensor opening should be cleaned with a dry cotton swab every three months, since dust on the lens can cause high readings. The unit should not be used within two metres of a humidifier, because fine water droplets can be mistaken for dust.

The recommended retail price is 349 euros. In February 2025 Lumen offered free replacement power adapters to owners of about 4,000 units made in the first six weeks of production, after some adapters became hot during use. Lumen said that no injuries had been reported. Units made after October 2024 are not affected. A review panel of 85 households rated the A3 at 4.3 out of 5, with praise for automatic mode and criticism of its size.

</details>

- [ ] **010** The Lumen A3's automatic mode keeps working when the internet connection goes down.
  - Proposed: `supported` (plain). Stated: "Automatic mode continues to work if the internet connection is lost".
- [ ] **011** An independent laboratory measured capture rates of 99.7 to 99.9 percent for the Lumen A3's HEPA layer.
  - Proposed: `supported` (plain). Stated: "measured between 99.7 and 99.9 percent".
- [ ] **012** Buying Lumen A3 replacement filters as a pack of two saves 20 euros compared with buying two single filters.
  - Proposed: `supported` (plain). Arithmetic: 2 x 65 - 110 = 20, from "65 euros, or 110 euros for a pack of two".
- [ ] **013** Lumen advises leaving the A3's ioniser off in rooms used by people with asthma.
  - Proposed: `supported` (plain). Stated: "recommends keeping it off in rooms used by people with asthma".
- [ ] **014** All Lumen A3 units sold in 2024 had power adapters that overheated.
  - Proposed: `partially_supported` (overstated). Only "about 4,000 units made in the first six weeks" were included, and only "some adapters became hot".
- [ ] **015** The Lumen A3's laser sensor measures fine particles every ten seconds and saves the readings to a memory card.
  - Proposed: `partially_supported` (plain). First part stated: "measures fine particles every ten seconds". No memory card is mentioned.
- [ ] **016** A panel of 85 households rated the Lumen A3 at 4.8 out of 5.
  - Proposed: `unsupported` (wrong_number). The rating was "4.3 out of 5".
- [ ] **017** The Lumen A3 went on sale in March 2023.
  - Proposed: `unsupported` (wrong_date). It "went on sale in September 2024". March 2023 is the A2's date.
- [ ] **018** The Lumen A2 is available in white and slate grey.
  - Proposed: `unsupported` (wrong_source). True in the A2 guide, but this source does not give the A2's colours.

### Lumen A2 air purifier: product guide + Lumen A3 air purifier: product guide

*(Source text for "Lumen A2 air purifier: product guide" is shown above.)*

*(Source text for "Lumen A3 air purifier: product guide" is shown above.)*

- [ ] **019** The Lumen A3 is designed for rooms nearly twice as large as the Lumen A2 is.
  - Proposed: `supported` (mixed_sources). 55 / 28 = 1.96, from "rooms of up to 28 square metres" and "rooms of up to 55 square metres".
- [ ] **020** Both the Lumen A2 and the Lumen A3 can connect over 5 GHz Wi-Fi.
  - Proposed: `partially_supported` (mixed_sources). True for the A3 ("2.4 GHz or 5 GHz Wi-Fi"). The A2 "does not support 5 GHz networks".
- [ ] **021** The combined filter in both the Lumen A2 and the Lumen A3 should be replaced about every twelve months.
  - Proposed: `partially_supported` (mixed_sources). True for the A3 ("about every twelve months"). The A2 needs it "about every eight months".
- [ ] **022** The recommended retail price of the Lumen A2 is 349 euros.
  - Proposed: `unsupported` (mixed_sources). 349 euros is the A3's price. For the A2, "recommended retail price is 189 euros".

### Halden Software: remote work policy

<details><summary>Source text: Halden Software: remote work policy</summary>

This policy applies to all permanent employees of Halden Software and took effect on 1 April 2024. It replaces the temporary arrangements introduced in 2020. Contractors and interns are covered by separate agreements.

Employees may work remotely for up to three days a week. Tuesdays are shared office days, and everyone who lives within 80 kilometres of an office is expected to attend in person. Teams may agree on one more shared day, but they are not required to do so. Employees in their first 90 days are expected to spend at least four days a week in the office so that they can get to know their team.

Fully remote contracts are available for roles that a director has approved as location independent. As of January 2024, 62 of the company's 410 employees had a fully remote contract. Requests are reviewed every quarter, and a decision is given in writing within 15 working days. An employee whose request is declined may apply again after six months.

Core hours are from 10:00 to 15:00 in the employee's home time zone. Outside core hours, employees may arrange their working time as they wish, provided that they complete their contracted hours. Nobody is expected to answer messages between 19:00 and 07:00, except employees on a paid on-call rota.

Halden provides a laptop, a monitor and a headset for home use. Employees may also claim up to 400 euros once every three years for a desk or chair. Receipts must be submitted within 60 days of purchase. Internet costs are not reimbursed. Equipment remains the property of the company and must be returned within 14 days of an employee's last day.

Employees may work from another country for up to 20 working days in a calendar year. The request must be made at least 30 days in advance and approved by both the line manager and the People team. Work from countries outside the European Economic Area also needs approval from the security team, and it may be refused for legal or tax reasons. Days spent on business trips do not count towards the limit.

Company laptops must be locked when unattended, and work must not be done on personal devices. Employees must use the company VPN on any network that is not their home or office network. Confidential calls should not be taken in public places. A lost or stolen laptop must be reported to the security team within four hours.

Managers should judge performance by results and not by online status. Halden does not use software that records keystrokes, screenshots or webcam images. Each team is asked to review its own working pattern twice a year.

In the staff survey of November 2024, 78 percent of respondents said that the policy helped them balance work and private life, while 19 percent said they felt less connected to colleagues. The survey had a response rate of 71 percent. The People team noted that the survey did not measure productivity and that no conclusions about output should be drawn from it.

The policy is reviewed every year in March. Questions should be sent to the People team. Repeated failure to follow the security rules may lead to the withdrawal of remote work rights, following a conversation with the employee and the line manager.

</details>

- [ ] **023** Halden employees have to tell the security team about a lost or stolen laptop within four hours.
  - Proposed: `supported` (plain). Stated: "must be reported to the security team within four hours".
- [ ] **024** Halden reimburses up to 400 euros for a home office desk or chair once every three years.
  - Proposed: `supported` (plain). Stated: "up to 400 euros once every three years for a desk or chair".
- [ ] **025** In January 2024, about 15 percent of Halden's employees had a fully remote contract.
  - Proposed: `supported` (plain). Arithmetic: 62 / 410 = 15.1%, from "62 of the company's 410 employees".
- [ ] **026** Halden's staff survey showed that the remote work policy improved both work-life balance and productivity.
  - Proposed: `partially_supported` (overstated). Balance: "78 percent of respondents said that the policy helped". But "the survey did not measure productivity".
- [ ] **027** Halden employees are free to work from any country for up to 20 working days a year.
  - Proposed: `partially_supported` (overstated). The 20 days are right, but the request must be "approved by both the line manager and the People team" and can be refused.
- [ ] **028** Halden gives employees a laptop, a monitor, a headset and a printer for working at home.
  - Proposed: `partially_supported` (plain). Source lists "a laptop, a monitor and a headset". No printer is mentioned.
- [ ] **029** Halden's remote work policy took effect on 1 January 2024.
  - Proposed: `unsupported` (wrong_date). It "took effect on 1 April 2024".
- [ ] **030** Halden's meal allowance for a full day of business travel is 45 euros.
  - Proposed: `unsupported` (wrong_source). True in the travel policy, but the remote work policy does not mention meals.
- [ ] **031** Halden monitors remote employees with software that takes screenshots.
  - Proposed: `unsupported` (plain). Contradicted: "does not use software that records keystrokes, screenshots or webcam images".

### Halden Software: business travel and expenses policy

<details><summary>Source text: Halden Software: business travel and expenses policy</summary>

This policy covers travel and expenses for all Halden Software staff, including contractors who travel at the company's request. It took effect on 1 July 2023 and was last amended on 15 January 2025.

All trips must be approved by the line manager before anything is booked. Trips that cost more than 2,500 euros in total also need approval from a director. Employees are asked to consider whether a video call would achieve the same result. Bookings are made through the company travel portal, which is run by an outside agency.

Employees should travel by train when the journey takes less than five hours door to door. Second-class rail tickets are standard, and first class is allowed when the journey is longer than three hours. Flights are booked in economy class. Premium economy may be booked for flights longer than seven hours. Business class is not reimbursed, except where an employee has a medical need that has been confirmed by the People team.

Hotel costs are reimbursed up to 140 euros a night, including breakfast. The limit rises to 190 euros in London, Paris, Zurich and Copenhagen. Employees who stay with friends or family may claim a flat allowance of 25 euros a night instead. Room service, minibar items and films are not reimbursed.

The daily meal allowance is 45 euros for a full day and 22 euros for the first and last day of a trip. Receipts are not required for meals within the allowance. Alcohol can be claimed only when an employee is hosting clients, and the names of the guests must be listed on the claim.

Taxis may be used when public transport is not available, when an employee is carrying heavy equipment, or after 22:00. Employees who use their own car are paid 0.30 euros per kilometre. Parking fees and road tolls are reimbursed, but fines are not.

Expense claims must be submitted within 30 days of the end of the trip. Claims are paid with the next salary, provided that they arrive before the 12th of the month. Claims submitted more than 90 days after a trip are not paid, unless a director agrees to an exception. Every receipt over 10 euros must be attached as a photograph or PDF.

Employees who travel on a Saturday or Sunday at the company's request receive the same amount of time off, which must be taken within eight weeks. Travel time during the week counts as working time up to a limit of ten hours a day.

The company insures employees on business trips for medical costs, lost luggage and trip cancellation. The insurance also covers up to five days of private travel added to the start or end of a trip. Any extra cost of a private extension is paid by the employee.

In 2024 Halden employees took 1,140 business trips, compared with 1,315 in 2023. Total spending on travel fell from 912,000 euros to 768,000 euros. The finance team attributes part of the fall to the train rule and part to fewer customer events, but has not measured the effect of each. Rail made up 46 percent of trips in 2024. Halden aims to raise that share to 60 percent by the end of 2026.

Questions about the policy should be sent to the finance team. False claims are treated as misconduct.

</details>

- [ ] **032** Halden's total travel spending was 144,000 euros lower in 2024 than in 2023.
  - Proposed: `supported` (plain). Arithmetic: "fell from 912,000 euros to 768,000 euros".
- [ ] **033** Halden pays back parking fees and road tolls but not fines.
  - Proposed: `supported` (plain). Stated: "Parking fees and road tolls are reimbursed, but fines are not".
- [ ] **034** A four-hour business flight at Halden would normally be booked in economy class.
  - Proposed: `supported` (plain). "Flights are booked in economy class" and premium economy is only for "flights longer than seven hours".
- [ ] **035** Halden's share of trips made by rail needs to rise by 14 percentage points to meet its goal for the end of 2026.
  - Proposed: `supported` (plain). Arithmetic: 60 - 46 = 14, from "Rail made up 46 percent of trips" and "to 60 percent by the end of 2026".
- [ ] **036** Halden's travel spending fell in 2024 because of the rule on taking the train.
  - Proposed: `partially_supported` (overstated). The rule is only part of the explanation, and the company "has not measured the effect of each".
- [ ] **037** Halden reimburses hotels up to 190 euros a night in London, Paris, Zurich, Copenhagen and Oslo.
  - Proposed: `partially_supported` (plain). Four cities are listed: "190 euros in London, Paris, Zurich and Copenhagen". Oslo is not.
- [ ] **038** Halden employees who use their own car for business travel are paid 0.45 euros per kilometre.
  - Proposed: `unsupported` (wrong_number). They are "paid 0.30 euros per kilometre".
- [ ] **039** Halden employees may work remotely for up to three days a week.
  - Proposed: `unsupported` (wrong_source). True in the remote work policy, but the travel policy does not mention it.

### Halden Software: remote work policy + Halden Software: business travel and expenses policy

*(Source text for "Halden Software: remote work policy" is shown above.)*

*(Source text for "Halden Software: business travel and expenses policy" is shown above.)*

- [ ] **040** At Halden, receipts for home furniture can be handed in up to 60 days after purchase, while travel claims are due within 30 days of the end of a trip.
  - Proposed: `supported` (mixed_sources). Both stated: "within 60 days of purchase" and "within 30 days of the end of the trip".
- [ ] **041** Halden's remote work policy and its travel policy both cover contractors.
  - Proposed: `partially_supported` (mixed_sources). Travel policy: "including contractors who travel". Remote policy: "Contractors and interns are covered by separate agreements".
- [ ] **042** Halden employees must submit the receipt for a home office chair within 30 days of buying it.
  - Proposed: `unsupported` (mixed_sources). The chair limit is "within 60 days of purchase". 30 days is for travel claims.

### Quillbase: plans, limits and service level agreement

<details><summary>Source text: Quillbase: plans, limits and service level agreement</summary>

Quillbase is a hosted document database for small and medium-sized teams. This page describes the plans offered from 1 February 2025. Customers who signed up earlier keep their old prices until 31 January 2026.

There are four plans. The Free plan includes 500 megabytes of storage and two users. The Starter plan costs 12 dollars per user per month and includes 10 gigabytes of storage. The Team plan costs 29 dollars per user per month and includes 100 gigabytes. The Enterprise plan is priced individually and starts at 50 users. Paying yearly reduces the price of the Starter and Team plans by 15 percent.

API requests are limited to 60 a minute on the Free plan, 600 a minute on Starter and 3,000 a minute on Team. Requests above the limit receive an error and are not queued. Customers on the Team plan can buy extra capacity in steps of 1,000 requests a minute for 40 dollars a month. Limits on the Enterprise plan are set in the contract.

Quillbase promises uptime of 99.5 percent a month on Starter and 99.9 percent on Team. Enterprise customers can choose 99.95 percent for an additional fee. The Free plan has no uptime commitment. Planned maintenance that is announced at least 72 hours in advance does not count as downtime.

If uptime falls below the promise, customers can request a credit of 10 percent of the monthly fee. The credit rises to 25 percent if uptime falls below 99 percent. Credits must be requested within 30 days and are applied to future invoices. They are never paid out in cash. Credits are the only compensation offered for downtime.

Email support is included in all paid plans. The target for a first reply is one working day on Starter and four working hours on Team. These are targets and not guarantees. Enterprise customers have phone support around the clock and a named contact. Users of the Free plan can ask questions in the community forum.

Backups are made every 24 hours on Starter and every six hours on Team. They are kept for seven days on Starter and 30 days on Team. The Free plan has no backups. Customers can restore a backup themselves from the dashboard. Restoring replaces the whole database, and single documents cannot be restored separately.

Customers can export their data at any time in JSON or CSV format. After a subscription is cancelled, the data stays available for export for 45 days and is then deleted. Accounts on the Free plan that have not been used for six months are deleted after two reminder emails.

New paid subscriptions can be refunded in full within 14 days. After that, fees that have already been paid are not refunded, but customers can cancel at any time and keep access until the end of the billing period. Registered charities receive a discount of 40 percent on the Team plan. Students can use the Starter plan free of charge for one year.

According to figures published by the company, average uptime across all paid plans in 2024 was 99.96 percent. The longest single outage lasted 47 minutes and took place on 9 August 2024. It affected customers in the European region only.

</details>

- [ ] **043** Quillbase customers cannot take a service credit as cash.
  - Proposed: `supported` (plain). Stated: "They are never paid out in cash".
- [ ] **044** After cancelling a Quillbase subscription, customers have 45 days to export their data before it is deleted.
  - Proposed: `supported` (plain). Stated: "available for export for 45 days and is then deleted".
- [ ] **045** Restoring a Quillbase backup overwrites the entire database and cannot be limited to one document.
  - Proposed: `supported` (plain). "Restoring replaces the whole database, and single documents cannot be restored separately".
- [ ] **046** Quillbase guarantees Team customers a first reply from email support within four working hours.
  - Proposed: `partially_supported` (overstated). Four hours is right for Team, but "These are targets and not guarantees".
- [ ] **047** The Quillbase Free plan includes 500 megabytes of storage, two users and five databases.
  - Proposed: `partially_supported` (plain). "500 megabytes of storage and two users" is stated. A number of databases is not.
- [ ] **048** Paying yearly makes the Quillbase Starter and Team plans 25 percent cheaper.
  - Proposed: `unsupported` (wrong_number). The reduction is "by 15 percent".
- [ ] **049** Quillbase pays security researchers rewards of up to 5,000 dollars.
  - Proposed: `unsupported` (wrong_source). True in the security overview, but this page does not mention rewards.
- [ ] **050** Quillbase puts API requests above the limit in a queue and handles them later.
  - Proposed: `unsupported` (plain). Contradicted: "receive an error and are not queued".

### Quillbase: security overview

<details><summary>Source text: Quillbase: security overview</summary>

This page describes how Quillbase protects customer data. It was last updated on 20 May 2025.

Quillbase stores data in two regions, Frankfurt and Virginia. Customers choose a region when they create a database and cannot change it later without help from support. Data is not copied between regions, with the exception of account details such as names and billing addresses, which are held in Frankfurt.

All data is encrypted in transit with TLS 1.3 and at rest with AES-256. Encryption keys are changed every 90 days. Enterprise customers can manage their own keys. On other plans the keys are managed by Quillbase, which means that a small number of its engineers could technically access customer data. Such access requires approval from two people and is logged.

Two-factor authentication is available on every plan and is compulsory for account owners on the Team and Enterprise plans. Single sign-on is offered on the Enterprise plan only. Passwords must have at least 12 characters. An account is locked for 30 minutes after ten failed attempts to sign in.

Activity logs show who read, changed or deleted a document. They are kept for 30 days on Team and for one year on Enterprise. Activity logs are not available on Free or Starter.

Quillbase received its SOC 2 Type II report in October 2024. The audit covered security and availability but not confidentiality or privacy. Work towards ISO 27001 certification began in January 2025, and the company expects the audit to take place in the first half of 2026. Quillbase is not certified for storing health records, and customers must not use it for data covered by HIPAA.

An outside company carries out a penetration test every year. The test in March 2025 found no critical problems, two problems of high severity and nine of medium or low severity. Both high-severity problems were fixed within 11 days. A summary of the report is available on request to customers who sign a confidentiality agreement.

Quillbase runs a reward programme for security researchers. Rewards range from 100 to 5,000 dollars, depending on severity. In 2024 the programme received 212 reports, of which 31 were valid. The total paid out was 27,400 dollars.

If customer data is exposed, Quillbase promises to inform the affected customers within 48 hours of confirming the incident. One incident has been confirmed so far. In June 2022 a wrongly configured storage folder made the email addresses of 340 users visible for around six hours. No documents or passwords were exposed. The company notified the users the following day and has since added automatic checks of storage settings.

Employees complete security training when they join and once a year after that. Background checks are carried out on engineers with access to live systems, but not on all staff. Laptops are encrypted and can be erased remotely.

Quillbase uses six subcontractors that may process customer data. The list is published, and customers are told at least 30 days before a new subcontractor is added. Customers who object may cancel and receive a refund for the unused part of their subscription. Quillbase does not use customer documents to train machine learning models and does not sell customer data.

</details>

- [ ] **051** Quillbase customers are not allowed to store data covered by HIPAA in the service.
  - Proposed: `supported` (plain). Stated: "customers must not use it for data covered by HIPAA".
- [ ] **052** Fewer than one in six reports sent to Quillbase's reward programme in 2024 turned out to be valid.
  - Proposed: `supported` (plain). Arithmetic: 31 / 212 = 14.6%, from "212 reports, of which 31 were valid".
- [ ] **053** Quillbase customers on the Team plan cannot use single sign-on.
  - Proposed: `supported` (plain). "Single sign-on is offered on the Enterprise plan only".
- [ ] **054** Quillbase notified the users affected by its 2022 data exposure the day after it happened.
  - Proposed: `supported` (plain). Stated: "The company notified the users the following day".
- [ ] **055** Quillbase's SOC 2 Type II audit covered security, availability, confidentiality and privacy.
  - Proposed: `partially_supported` (overstated). It covered "security and availability but not confidentiality or privacy".
- [ ] **056** Quillbase encrypts data at rest with AES-256, using keys kept in hardware security modules.
  - Proposed: `partially_supported` (plain). "at rest with AES-256" is stated. Hardware modules are not mentioned.
- [ ] **057** Quillbase locks an account after five failed attempts to sign in.
  - Proposed: `unsupported` (wrong_number). It locks "after ten failed attempts to sign in".
- [ ] **058** Quillbase received its SOC 2 Type II report in January 2025.
  - Proposed: `unsupported` (wrong_date). It came "in October 2024". January 2025 is when ISO 27001 work began.
- [ ] **059** Quillbase accounts on the Free plan can make 60 API requests a minute.
  - Proposed: `unsupported` (wrong_source). True on the plans page, but the security overview does not mention API limits.

### Quillbase: plans, limits and service level agreement + Quillbase: security overview

*(Source text for "Quillbase: plans, limits and service level agreement" is shown above.)*

*(Source text for "Quillbase: security overview" is shown above.)*

- [ ] **060** The Quillbase Team plan costs 29 dollars per user per month and keeps activity logs for 30 days.
  - Proposed: `supported` (mixed_sources). Both stated: "The Team plan costs 29 dollars per user per month" and "kept for 30 days on Team".
- [ ] **061** The Quillbase Starter plan includes both backups and activity logs.
  - Proposed: `partially_supported` (mixed_sources). Backups: "every 24 hours on Starter". Logs: "not available on Free or Starter".

### Driftwell sleep app: first trial (2022)

<details><summary>Source text: Driftwell sleep app: first trial (2022)</summary>

Driftwell is a mobile app that teaches techniques from cognitive behavioural therapy to people who sleep badly. This summary describes the first controlled trial of the app, which was carried out by the fictional Arden Institute between February and August 2022.

The trial enrolled 240 adults aged 25 to 60 who had reported trouble sleeping on at least three nights a week for three months or longer. People with sleep apnoea, shift workers and people who were already taking sleep medication were excluded. Participants were recruited through general practices in two cities. Women made up 64 percent of the group, and the average age was 43.

Participants were assigned at random to one of two groups of equal size. One group used the app for eight weeks. The other group received a leaflet with general advice about sleep. Participants could not be blinded, because they knew whether they were using an app or a leaflet. The researchers who analysed the results did not know which group was which.

The main measure was the Insomnia Severity Index, a questionnaire scored from 0 to 28 on which a higher score means worse sleep. After eight weeks the average score in the app group had fallen from 17.2 to 11.4. In the leaflet group it had fallen from 17.0 to 14.9. The difference between the groups was statistically significant.

Participants also kept a sleep diary. People in the app group reported falling asleep 19 minutes faster on average than at the start, compared with 7 minutes faster in the leaflet group. Total sleep time rose by 24 minutes in the app group and 15 minutes in the leaflet group, a difference that was not statistically significant. Sleep was not measured with wearable devices or in a laboratory.

In the app group, 91 of the 120 participants completed the eight-week course. The most common reason for stopping was lack of time. In the leaflet group, 108 participants completed the final questionnaire. People who dropped out were included in the analysis using their last recorded score.

Eleven people in the app group reported feeling more tired during the first two weeks. This is a known effect of limiting time in bed, which is one of the techniques taught by the app. No serious side effects were reported.

Participants were not followed after the eighth week, so the trial does not show whether the improvement lasted. The researchers also noted that the leaflet group received less attention than the app group, which may explain part of the difference. They called for a longer trial that compares the app with treatment by a therapist.

The trial was funded by Driftwell Limited, the company that makes the app. The company supplied the app free of charge and had no role in the analysis. One of the five authors had previously worked for the company as a paid adviser.

The authors concluded that the app may be a useful first step for adults with mild to moderate insomnia who are waiting for treatment. They wrote that it should not replace medical care, and that the results cannot be applied to teenagers or to people over 60, who were not studied. The results were published in March 2023.

</details>

- [ ] **062** About three quarters of the people given the app in the 2022 Driftwell trial completed the eight-week course.
  - Proposed: `supported` (plain). Arithmetic: 91 / 120 = 75.8%, from "91 of the 120 participants completed".
- [ ] **063** In the 2022 Driftwell trial, the gain in total sleep time was not significantly different between the app and leaflet groups.
  - Proposed: `supported` (plain). Stated: "a difference that was not statistically significant".
- [ ] **064** One of the authors of the 2022 Driftwell trial had been a paid adviser to the company that makes the app.
  - Proposed: `supported` (plain). Stated: "had previously worked for the company as a paid adviser".
- [ ] **065** The 2022 Driftwell trial cannot tell us whether the improvement in sleep lasted beyond eight weeks.
  - Proposed: `supported` (plain). "the trial does not show whether the improvement lasted".
- [ ] **066** The 2022 Driftwell trial showed that the app reduces insomnia in adults of all ages.
  - Proposed: `partially_supported` (overstated). It enrolled "adults aged 25 to 60", and the results do not apply to "people over 60, who were not studied".
- [ ] **067** Because app users in the 2022 trial gained more minutes of sleep than the leaflet group, the trial proves that Driftwell makes people sleep longer.
  - Proposed: `partially_supported` (overstated). The gains are right ("24 minutes in the app group and 15 minutes"), but the difference "was not statistically significant".
- [ ] **068** The results of the first Driftwell trial were published in August 2022.
  - Proposed: `unsupported` (wrong_date). "The results were published in March 2023". August 2022 is when the trial ended.
- [ ] **069** The Driftwell app cost 60 pounds per person.
  - Proposed: `unsupported` (wrong_source). True in the 2024 summary. This source gives no price and says the app was supplied "free of charge".

### Driftwell sleep app: follow-up trial (2024)

<details><summary>Source text: Driftwell sleep app: follow-up trial (2024)</summary>

This summary describes the second trial of the Driftwell sleep app. It was led by the fictional University of Marlow and ran from January 2023 to June 2024. Its aim was to find out whether the effects of the app last, and how the app compares with treatment by a therapist.

The trial enrolled 366 adults aged 25 to 75. It was larger than the earlier trial and, unlike that trial, included people over 60, who made up 28 percent of participants. People with sleep apnoea and shift workers were again excluded. People taking sleep medication could take part if their dose had been stable for at least two months.

Participants were assigned at random to one of three groups of 122 people. The first group used the app for eight weeks. The second had six weekly video sessions with a therapist. The third was placed on a waiting list and was offered the app after the study ended.

The main measure was again the Insomnia Severity Index, on which a higher score means worse sleep. After eight weeks the average score had fallen by 5.1 points in the app group, 7.6 points in the therapist group and 1.3 points in the waiting list group. Both treatments worked better than waiting. Therapy worked better than the app, and the difference between the two was statistically significant.

Participants were contacted again after six and twelve months. After twelve months the app group had kept a reduction of 3.8 points and the therapist group a reduction of 7.0 points. The waiting list group was not followed after eight weeks, because its members had been given the app by then.

A subgroup of 90 participants wore a wrist sensor for two weeks. In this subgroup the app group fell asleep 9 minutes faster than before, which is less than the 21 minutes that the same people reported in their diaries. The researchers said that diaries may overstate the benefit.

Among participants over 60, the average fall in the app group was 3.2 points. The researchers described this result as uncertain, because only 34 people over 60 had been assigned to the app. Several of them said that the text in the app was too small.

In the app group, 79 of 122 participants completed the course. In the therapist group, 109 attended all six sessions. Two participants in the app group and one in the therapist group left the trial because of daytime sleepiness. One car accident without injuries was reported in the app group. An independent panel judged that a link to the app was possible but not proven.

The cost of the app was 60 pounds per person, compared with 420 pounds for the six sessions with a therapist. The researchers did not carry out a full analysis of cost-effectiveness.

The trial was funded by a public research council. Driftwell Limited supplied the app at a reduced price but had no other involvement. None of the authors had worked for the company.

The authors concluded that the app gives a modest and lasting benefit, and that therapy remains the better option where it is available. They suggested offering the app to people on waiting lists. They said that more research is needed on older adults and on people with depression, who were not studied separately. The results were published in October 2024.

</details>

- [ ] **070** In the 2024 Driftwell trial, sessions with a therapist lowered insomnia scores more than the app did after eight weeks.
  - Proposed: `supported` (plain). "7.6 points in the therapist group" against "5.1 points in the app group".
- [ ] **071** In the 2024 Driftwell trial, wrist sensors showed a smaller improvement in the time taken to fall asleep than the participants' own diaries did.
  - Proposed: `supported` (plain). "9 minutes faster than before, which is less than the 21 minutes".
- [ ] **072** The Driftwell app caused a car accident during the 2024 trial.
  - Proposed: `partially_supported` (overstated). One accident was reported, but the link was "possible but not proven".
- [ ] **073** The 2024 trial established that the Driftwell app lowers insomnia scores in people over 60.
  - Proposed: `partially_supported` (overstated). Scores fell by "3.2 points", but the result was described "as uncertain".
- [ ] **074** People in the therapist group of the 2024 Driftwell trial had six weekly video sessions of 50 minutes each.
  - Proposed: `partially_supported` (plain). "six weekly video sessions with a therapist" is stated. Their length is not.
- [ ] **075** Twelve months after the 2024 Driftwell trial began, the app group had kept a reduction of 5.1 points on the insomnia scale.
  - Proposed: `unsupported` (wrong_number). After twelve months it was "a reduction of 3.8 points". 5.1 is the eight-week figure.
- [ ] **076** The 2024 trial found that the Driftwell app worked better than sessions with a therapist.
  - Proposed: `unsupported` (plain). Reversed: "Therapy worked better than the app".

### Driftwell sleep app: first trial (2022) + Driftwell sleep app: follow-up trial (2024)

*(Source text for "Driftwell sleep app: first trial (2022)" is shown above.)*

*(Source text for "Driftwell sleep app: follow-up trial (2024)" is shown above.)*

- [ ] **077** The second Driftwell trial included people over 60, whereas the first did not.
  - Proposed: `supported` (mixed_sources). "adults aged 25 to 60" in the first, "included people over 60" in the second.
- [ ] **078** Both Driftwell trials compared the app with treatment by a therapist.
  - Proposed: `partially_supported` (mixed_sources). Only the second did ("six weekly video sessions with a therapist"). The first used "a leaflet with general advice".
- [ ] **079** Both Driftwell trials were paid for by a public research council.
  - Proposed: `partially_supported` (mixed_sources). True of the second ("funded by a public research council"). The first "was funded by Driftwell Limited".
- [ ] **080** The first Driftwell trial enrolled 366 adults.
  - Proposed: `unsupported` (mixed_sources). The first "enrolled 240 adults". 366 is the second trial.

### A short history of Marrow Bridge

<details><summary>Source text: A short history of Marrow Bridge</summary>

Marrow Bridge crosses the River Elling in the centre of the town of Port Ellery. It is a steel arch bridge with a main span of 164 metres and a total length of 312 metres. It carries two lanes of road traffic, two tram tracks and a footpath on each side.

The first bridge on the site was a wooden crossing built in 1791. It was destroyed by a flood in February 1838, and for eleven years people crossed the river by ferry. A stone bridge with five arches opened in 1849. By the 1910s it was too narrow for the traffic of the growing port, and its low arches prevented larger boats from passing.

The town council held a design competition in 1921, which attracted 27 entries. The winner was the engineer Ida Marrow, who was 34 years old at the time. It is often said that she was the first woman to design a major bridge in the country, but the town archive notes that this has never been confirmed. The bridge was known as the New Bridge until 1956, when it was renamed after her, three years after her death.

Construction began in May 1924 and was expected to take three years. It took nearly five, because of a steelworkers' strike in 1926 and difficult ground on the east bank. Nine workers died during construction, and a plaque on the west tower lists their names. The bridge opened on 14 March 1929. The final cost was 1.9 million crowns, compared with a budget of 1.2 million.

Trams began to cross the bridge in 1931. The tracks were removed in 1962, when the town closed its tram network, and were laid again for the new tram line in 2019. During the war the bridge was damaged by bombing in April 1943 and was closed to vehicles for seven weeks. It remained open to pedestrians for most of that time.

Until 1968 vehicles had to pay a toll. Pedestrians and cyclists never paid. The two former toll houses still stand on the west bank. One is now a small museum, open from April to October, and the other is a cafe.

An inspection in 2008 found rust in 40 of the 212 vertical hangers. A repair programme between 2010 and 2013 replaced all of the hangers and repainted the bridge. It cost 23 million euros, of which the national government paid 60 percent. The bridge had been painted dark red since the 1950s, and the repair returned it to its original grey-green colour. The choice was unpopular at first: in a newspaper poll, 57 percent of readers said they preferred red.

The bridge was given protected status as a historic monument in 1987. Any change to its appearance must be approved by the national heritage office. The addition of lighting in 2016 was approved on condition that the lamps are switched off at midnight.

About 21,000 vehicles crossed the bridge every day in 2018. The number had fallen to around 15,500 by 2023, after the tram returned and one traffic lane in each direction was removed. The weight limit for vehicles is 18 tonnes. The next major inspection is planned for 2028. Engineers estimate that the bridge can remain in use until at least 2080 if it is maintained regularly.

</details>

- [ ] **081** Building Marrow Bridge cost 700,000 crowns more than its budget.
  - Proposed: `supported` (plain). Arithmetic: "1.9 million crowns, compared with a budget of 1.2 million".
- [ ] **082** The bridge was named after Ida Marrow three years after she died.
  - Proposed: `supported` (plain). Stated: "renamed after her, three years after her death".
- [ ] **083** Daily vehicle traffic on Marrow Bridge fell by roughly a quarter between 2018 and 2023.
  - Proposed: `supported` (plain). Arithmetic: 21,000 to 15,500 is -26%, from "had fallen to around 15,500 by 2023".
- [ ] **084** Every vertical hanger on Marrow Bridge was replaced in the repairs of 2010 to 2013.
  - Proposed: `supported` (plain). Stated: "replaced all of the hangers".
- [ ] **085** Ida Marrow was the first woman to design a major bridge in the country.
  - Proposed: `partially_supported` (overstated). "It is often said", but "this has never been confirmed".
- [ ] **086** A steelworkers' strike in 1926 lasted eleven weeks and delayed the building of Marrow Bridge.
  - Proposed: `partially_supported` (plain). "a steelworkers' strike in 1926" and the delay are stated. The length of the strike is not.
- [ ] **087** The main span of Marrow Bridge is 312 metres long.
  - Proposed: `unsupported` (wrong_number). "a main span of 164 metres and a total length of 312 metres".
- [ ] **088** Marrow Bridge opened in May 1924.
  - Proposed: `unsupported` (wrong_date). "The bridge opened on 14 March 1929". May 1924 is when construction began.

### Port Ellery tram line: five-year review

<details><summary>Source text: Port Ellery tram line: five-year review</summary>

This review looks at the first five years of the tram line in Port Ellery. The line opened on 7 September 2019, 57 years after the town's old tram network closed. It runs for 11.4 kilometres from the central station to the university campus, crosses Marrow Bridge and has 19 stops.

Planning began in 2009. The town council approved the project in 2013 by 24 votes to 21, after a long public debate. Construction started in April 2016. The line was due to open in late 2018 but was delayed by about nine months, mainly because old water pipes beneath Harbour Street had to be moved. The final cost was 286 million euros, which was 34 million more than planned. The European Union contributed 90 million euros, and the rest was paid by the national government and the town.

Before opening, planners forecast 32,000 passengers on an average weekday by the fifth year. In 2020 the pandemic reduced the number to 11,000. It recovered to 24,000 in 2022 and reached 29,500 in 2024. The line has therefore grown steadily since 2020 but has not yet reached its forecast.

Trams run every six minutes at peak times and every twelve minutes in the evening. There is no night service. In 2024, 93 percent of trams arrived within three minutes of the timetable, against a target of 95 percent. The most common causes of delay were cars parked on the tracks and faulty doors.

A single ticket costs 2.80 euros and is valid for 75 minutes on trams and buses. A monthly pass costs 54 euros. Children under 12 travel free. The town tested free travel on Sundays between May and September 2023. Passenger numbers on Sundays rose by 22 percent during the test, but the council did not continue it because of the cost.

The fleet consists of 22 trams, each of which carries up to 210 passengers. All of them have low floors and space for two wheelchairs. Sixteen of the 19 stops have step-free access. The remaining three are due to be rebuilt by 2027. The trams run on electricity bought under a contract for renewable energy.

The review also looked at traffic. The number of cars entering the town centre fell by 14 percent between 2018 and 2024. The authors point out that parking charges were doubled in 2021, so the fall cannot be credited to the tram alone. Air quality at the monitoring station on Harbour Street improved over the same period, with nitrogen dioxide down by 27 percent. Cleaner cars are likely to have contributed.

There have been 38 collisions between trams and other road users since the line opened, most of them minor. One cyclist died in an accident in October 2021. Speed at that crossing was then reduced from 40 to 25 kilometres an hour, and no serious accident has happened there since.

In a survey of 2,050 residents in 2024, 68 percent said that the tram had made the town a better place to live. Shopkeepers were less positive. Of the 140 who replied, 45 percent said that trade had improved, 30 percent saw no change and 25 percent said that it had become worse.

The council is studying an extension of 4.2 kilometres to the hospital. A decision is expected in 2026. If it is approved, the extension could open in 2031 at the earliest.

</details>

- [ ] **089** The Port Ellery tram missed its punctuality target in 2024.
  - Proposed: `supported` (plain). "93 percent of trams arrived within three minutes of the timetable, against a target of 95 percent".
- [ ] **090** In 2024, the Port Ellery tram carried 2,500 fewer passengers on an average weekday than planners had forecast for its fifth year.
  - Proposed: `supported` (plain). Arithmetic: 32,000 - 29,500, from "forecast 32,000 passengers" and "reached 29,500 in 2024".
- [ ] **091** The speed limit for trams was cut to 25 kilometres an hour at the crossing where a cyclist was killed in 2021.
  - Proposed: `supported` (plain). "reduced from 40 to 25 kilometres an hour".
- [ ] **092** The Port Ellery tram cut the number of cars entering the town centre by 14 percent.
  - Proposed: `partially_supported` (overstated). The number fell by 14 percent, but "the fall cannot be credited to the tram alone".
- [ ] **093** The Port Ellery tram line has 22 low-floor trams with free Wi-Fi on board.
  - Proposed: `partially_supported` (plain). "The fleet consists of 22 trams" and low floors are stated. Wi-Fi is not.
- [ ] **094** The Port Ellery tram line cost 90 million euros more than planned.
  - Proposed: `unsupported` (wrong_number). It cost "34 million more than planned". 90 million is the EU contribution.
- [ ] **095** The town council approved the Port Ellery tram project in 2009.
  - Proposed: `unsupported` (wrong_date). "The town council approved the project in 2013". Planning began in 2009.
- [ ] **096** Vehicles heavier than 18 tonnes may not use Marrow Bridge.
  - Proposed: `unsupported` (wrong_source). True in the bridge history, but this review gives no weight limit.
- [ ] **097** After a successful test, Port Ellery made tram travel free on Sundays permanently.
  - Proposed: `unsupported` (plain). "the council did not continue it because of the cost".

### A short history of Marrow Bridge + Port Ellery tram line: five-year review

*(Source text for "A short history of Marrow Bridge" is shown above.)*

*(Source text for "Port Ellery tram line: five-year review" is shown above.)*

- [ ] **098** Trams returned to Marrow Bridge 57 years after the town's old tram network closed.
  - Proposed: `supported` (mixed_sources). 1962 to 2019, from "closed its tram network" and "57 years after the town's old tram network closed".
- [ ] **099** The European Union helped to pay for both the Port Ellery tram line and the 2010 to 2013 repair of Marrow Bridge.
  - Proposed: `partially_supported` (mixed_sources). Tram: "The European Union contributed 90 million euros". For the bridge, only the national government is named as a contributor.
- [ ] **100** The repair of Marrow Bridge between 2010 and 2013 cost 286 million euros.
  - Proposed: `unsupported` (mixed_sources). The repair "cost 23 million euros". 286 million is the tram line.
