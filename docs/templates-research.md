# Document template research (2026-11-28)

Collected by a research agent; not independently re-checked.
**No official Tamil Nadu template was obtained.** Tamil samples are from blogs (low reliability),
read through a summarising fetch tool. A Tamil reader must check every Tamil string.
Unless marked [S] (seen in a sample), field keys, labels and required/optional choices are inferred.
Official model deeds may be at tnreginet.net/english/forms.asp (connection was refused).

## Build rules
- User decision (2026-11-28): the Tamil format (section order, clauses, fields) is used for every
  language, but the final document is written in the dictation language (ta, te, hi, kn).
  Headings and fixed wording therefore need te, hi and kn versions. No other regional formats.
- Documents 2, 3, 5 share a letter layout. Documents 1, 4 share parties, clauses, schedule, witnesses.
- Never invent values; show blanks. Sample defaults (rent due day 7, term 11 months, notice 2 months,
  sale completion 3 months) and forfeiture / double-refund terms need user confirmation.
- Generate amounts-in-words and sale balance in code.
- Documents 1 and 4: show "draft only, verify stamp duty and registration".
- Warn if rental deposit is more than 3 x monthly rent.

## 1. வீட்டு வாடகை ஒப்பந்தப் பத்திரம் (House rental agreement)
Order [S]: title; date; 1st party (owner) «1வது பார்ட்டி (வீட்டின் உரிமையாளர்)»; 2nd party
«2வது பார்ட்டி (வாடகைதாரர்)»; recital; lead-in «ஆக, நாம் 1,2 ம் பார்ட்டிகளும் சேர்ந்து மனப்பூர்வமாய்
சம்மதித்து எழுதிக் கொண்ட வாடகை ஒப்பந்தப் பத்திரம் என்னவென்றால்»; numbered clauses; closing «இப்படியாக நாம்
இரண்டு பார்ட்டிகளும் சேர்ந்து மனப்பூர்வமாய் சம்மதித்து எழுதிக் கொண்ட வீட்டு வாடகை ஒப்பந்தப் பத்திரம்.»;
«வாடகை சொத்து விபரம்»; signatures; «சாட்சிகள்» 1, 2.
Clauses (summary): rent in figures and words, due day; interest-free advance refunded on vacating;
return in same condition, damage deducted; tenant pays metered electricity; fixed common charge;
term with start/end; written notice either side; renewal by consent; residential use only;
no subletting; vacate after 3 consecutive unpaid months.
Fields: agreement_date, execution_place?, owner_name, owner_relation_name?, owner_age?, owner_address,
owner_contact?, tenant_name, tenant_relation_name?, tenant_age?, tenant_address, tenant_contact,
property_address, property_description, monthly_rent, rent_due_day, advance_amount, common_charges?,
term_months, start_date, end_date, possession_date?, notice_period_months, furniture_fittings?,
witness1_name, witness2_name, witness1_address?, witness2_address?
Sources: cchepnlg.blogspot.com/2018/01/blog-post_19.html (two other blogs repeat the same text)
Legal (verify): TN tenancy Act 2017 as amended, s.4 written agreement registered with Rent Authority;
s.7 subletting only with written consent; deposit up to 3 months' rent unless agreed otherwise,
refund within 1 month (section number unconfirmed) - prsindia.org/files/bills_acts/acts_states/tamil-nadu/2017/2017TN42.pdf
Sub-Registrar registration compulsory for leases over one year (Registration Act s.17(1)(d)).
Stamp duty under 30 years: 1% incl. deposit (law-firm table on legal500.com; base unconfirmed).

## 2. காவல் நிலைய புகார் மனு (Police complaint)
Order (merged from 3 samples): «அனுப்புநர்»; «பெறுநர்» «காவல் ஆய்வாளர் அவர்கள்», «... காவல் நிலையம்»;
«பொருள்:»; «மதிப்பிற்குரிய ஐயா,»; body; request starting «ஆகையால்,»; «நன்றி»; «இப்படிக்கு,» (கையொப்பம்);
«இடம்:» «நாள்:»; «இணைப்பு:». Suggested request (composed): «எனவே, இது குறித்து விசாரித்து உரிய சட்ட
நடவடிக்கை எடுக்குமாறு பணிவுடன் கேட்டுக்கொள்கிறேன்.»
Fields: complainant_name, complainant_age?, complainant_relation_name?, complainant_address,
complainant_phone, police_station_name, police_station_place, subject, incident_date, incident_time?,
incident_place, incident_description, accused_details?, loss_details?, item_identifiers?,
witness_details?, prior_action?, relief_requested, complaint_date, complaint_place, enclosures?
Sources: pothunalam.com (police complaint format), svat21.in (complaint letter posts)

## 3. முகவரி மாற்றக் கோரிக்கைக் கடிதம் (Address change request)
No address-change sample found. Layout from bank letters; address wording is composed.
Order: «அனுப்புநர்:»; «பெறுநர்:» «வங்கி மேலாளர் அவர்கள்,»; «பொருள்:» «முகவரி மாற்றம் கோருதல் தொடர்பாக»;
«ஐயா,»; body with account number, «பழைய முகவரி», «புதிய முகவரி»; request «எனவே, எனது கணக்கில் புதிய
முகவரியைப் பதிவு செய்யுமாறு பணிவுடன் கேட்டுக்கொள்கிறேன்.»; «நன்றி.»; «இப்படிக்கு,»; «இடம்:» «நாள்:»; «இணைப்பு:».
For a government office, change recipient and use a generic reference number.
Fields: applicant_name, applicant_phone, recipient_designation, recipient_office_name,
recipient_office_place, reference_type?, reference_number (required for bank), old_address,
new_address, effective_date?, change_reason?, address_proof_type, enclosures?, letter_date, letter_place
Sources: svat21.in/2021/03 bank manager letters

## 4. கிரைய ஒப்பந்தப் பத்திரம் (Property sale agreement) - one sample only
Order: title; date and place; buyer then seller (CHECK order on source page); lead-in «நாமிருவரும்
சம்மதித்து எழுதிக் கொண்ட கிரைய ஒப்பந்த பத்திரம்.»; how seller got title (free text); terms; closing
containing «முழு சம்மதத்துடன் ஏற்படுத்திக்கொண்ட விற்பனை ஒப்பந்த பத்திரம்»; «சொத்து விவரம்»; signatures; «சாட்சிகள்».
Clauses: price in figures and words; advance paid; buyer pays balance and registers within period or
forfeits advance; seller registers and gives possession or repays double the advance; seller declares
no disputes/encumbrances and must clear later defects.
Schedule includes boundaries «வடக்கு», «தெற்கு», «கிழக்கு», «மேற்கு» and market value.
Fields: agreement_date, execution_place, buyer_/seller_ (name, relation_name, age, address, id_proof?),
title_history, parent_deed_number, parent_deed_year, parent_deed_book_volume_pages?, sale_price,
advance_amount, advance_payment_mode?, balance_amount (computed), completion_period_months,
registration_district, sub_registrar_office, property_district, property_taluk, property_village,
street_door_number?, survey_number, block_number?, town_survey_number?, patta_number?, land_area_sqft,
built_up_area_sqft?, boundary_north/south/east/west, market_value, witness1/2 name and address
Source: mayadigimedia.blogspot.com/2015/02/blog-post_35.html
Legal (verify): registration of sale agreements compulsory in TN (read in Bill 21 of 2012, not the
enacted Act); an agreement does not transfer ownership (secondary summaries of Suraj Lamp, 2011);
stamp duty Rs 200 from May 2024 (secondary sources).

## 5. கோரிக்கை மனு (Petition to Collector / Tahsildar)
Chosen as a general office document; how common it is was not measured. No Tahsildar sample.
Order: «அனுப்புநர்»; «பெறுநர்» «உயர்திரு மாவட்ட ஆட்சியர் அவர்கள்,» or «உயர்திரு வட்டாட்சியர் அவர்கள்,»;
«மதிப்பிற்குரிய ஐயா,»; «பொருள்:» «... கோரி மனு»; facts; request; «நன்றி»; «இப்படிக்கு தங்கள் உண்மையுள்ள,»;
«நாள்:» «இடம்:»; «இணைக்கப்பட்ட ஆவணங்கள்:».
Fields: petitioner_name, petitioner_relation_name?, petitioner_address, petitioner_phone?,
recipient_designation, recipient_office_address, subject, grievance_description, request_details,
property_survey_number?, property_village_taluk?, previous_petition_reference?, co_petitioners?,
petition_date, petition_place, enclosures?
Source: pothunalam.com (manu format)
(? = optional)
