# UI contract (locked in step 1)

Source: `CareTogetherLiveBetter_dashboard.html`. Every page built in later steps must follow this file.
Changing it needs the command **UNLOCK UI**.

## Rules
1. `assets/style.css` is the HTML `<style>` block copied verbatim (293 lines). Never edit it.
2. `assets/dash_compat.css` may only undo Dash's own component styling. It never adds design.
3. Use the class names and element ids below exactly as written, on the same kind of element as in the HTML.
4. Drop-downs are native `<select>` (`html.Select`). The search box is `dcc.Input`. Do not use `dcc.Dropdown` in the shell.
5. Icons come from `config/icons.py` (copied from the HTML). Chart and map colours come from `config/theme.py` only.
6. Text labels, tab order and wording stay as in the HTML. Dates use the HTML format (for example `Fri, 13 Nov 2026`).

## Tab order (sidebar)
| # | Tab id | Panel id | Label |
|---|---|---|---|
| 1 | `t-overview` | `p-overview` | Overview: all data |
| 2 | `t-falls` | `p-falls` | Falls risk by location |
| 3 | `t-steps` | `p-steps` | Daily steps by location |
| 4 | `t-residents` | `p-residents` | Residents ranked by risk |
| 5 | `t-history` | `p-history` | Medical History |
| 6 | `t-plans` | `p-plans` | Care plans |
| 7 | `t-risk` | `p-risk` | Risk details |
| 8 | `t-data` | `p-data` | Data and sources |
| 9 | `t-emg` | `p-emg` | Emergency Location Tracking |

## Element ids (114)
- **Shell (header, sidebar, filters):** `asOf`, `cpCount`, `emgCount`, `fClear`, `fCouncil`, `fLoc`, `fQ`, `fSet`, `fState`, `fSub`, `hiCount`, `p-data`, `p-emg`, `p-falls`, `p-history`, `p-overview`, `p-plans`, `p-residents`, `p-risk`, `p-steps`, `t-data`, `t-emg`, `t-falls`, `t-history`, `t-overview`, `t-plans`, `t-residents`, `t-risk`, `t-steps`, `toast`, `whoUser`
- **Overview:** `kpis`, `ovObs`, `ovRisk`, `ovSteps`, `ovTop`
- **Falls and steps:** `fRisk`, `fallsLoc`, `sSteps`, `stepsLoc`
- **Residents:** `addFor`, `cpFor`, `detail`, `m1`, `m2`, `m3`, `m4`, `mhFor`, `tBody`, `tCount`
- **Medical History and access gate:** `cmtText`, `gateComment`, `gateMsg`, `gateReason`, `mh-t-log`, `mh-t-meds`, `mh-t-overview`, `mh-t-plan`, `mh-t-visits`, `mhBody`, `mhRes`, `mhRisk`
- **Care plans:** `cpAgDate`, `cpAgHow`, `cpAgName`, `cpAgRel`, `cpAsOf`, `cpDecMsg`, `cpDecNote`, `cpKpis`, `cpLog`, `cpMsg`, `cpNew`, `cpNote`, `cpReason`, `cpRows`
- **Risk details:** `rInf`, `rReasons`, `rReasonsBox`, `rulesF`, `rulesI`
- **Data and sources:** `fRes`, `fWear`, `allObs`, `allRes`, `allWear`, `dlCsv`, `obsCount`, `obsForm`, `obsStatus`, `oDate`, `oNote`, `oRes`, `oRole`, `oTemp`, `oType`, `resStatus`, `siteRows`, `sRes`, `sWear`, `wearCount`, `wearStatus`
- **Emergency:** `emgAccess`, `emgAll`, `emgClock`, `emgConsent`, `emgDetail`, `emgKpis`, `emgLegend`, `emgList`, `emgListNote`, `emgMap`, `emgMapNote`, `emgMapTitle`

## CSS classes (187, all defined in style.css)
`active`, `al-ic`, `al-meta`, `al-name`, `al-top`, `alert-row`, `allergy`, `asof`, `avatar`, `b-High`, `b-Low`, `b-Moderate`, `badge`, `big`, `brand`, `brand-left`, `brand-right`, `btn`, `card`, `chart-box`, `chg`, `chip`, `clear`, `click`, `cmt-form`, `cols`, `cond`, `count`, `cp-diff`, `cp-draft`, `cp-edit`, `cp-flag`, `cp-list`, `cp-mark`, `cp-new-row`, `cp-ver`, `cp-vhead`, `cpb`, `cpb-add`, `cpb-chg`, `cpb-first`, `cpb-rm`, `cur`, `d-Change`, `d-New`, `d-Stopped`, `detail`, `detail-head`, `disclaimer`, `dot`, `draft`, `emg-detail`, `emg-home`, `emg-log`, `emg-map`, `emg-pin`, `emg-split`, `emg-steps`, `emg-tag`, `emg-tiles`, `empty`, `err`, `facts`, `filters`, `form-grid`, `full`, `g2`, `g3`, `g5`, `gate`, `gate-grid`, `grid`, `grow`, `hd`, `ic`, `k`, `kpi`, `kv`, `l`, `layout`, `lbl`, `lead`, `legend`, `levels`, `link`, `ln`, `loc-card`, `log-cmt`, `log-tbl`, `log-why`, `logo`, `m`, `med`, `mh`, `mh-bar`, `mh-cardhead`, `mh-head`, `mh-layout`, `mh-pick`, `mh-pills`, `mh-side`, `mh-vtabs`, `mid`, `mini`, `n`, `nm`, `nochg`, `note`, `obs`, `offline`, `on`, `open`, `panel`, `pill`, `pill-line`, `pill-soft`, `prev`, `primary`, `pulse`, `r`, `reasons`, `rejected`, `res-card`, `row`, `rs`, `rule`, `rules`, `scorebar`, `section-head`, `sel`, `side`, `side-foot`, `sm`, `split`, `sr`, `src-num`, `st`, `st-Acknowledged`, `st-Agreed`, `st-Declined`, `st-Open`, `st-Pending`, `st-Resolved`, `stackbar`, `status`, `sub`, `subtab`, `subtabs`, `t-Change`, `t-New`, `t-Stopped`, `tab`, `table-wrap`, `tabs`, `tag`, `tall`, `team`, `tile`, `tiles`, `tl`, `tl-body`, `tl-date`, `tl-item`, `tl-main`, `tl-rail`, `tl-side`, `tl-wrap`, `toast`, `top`, `top-inner`, `trail-tbl`, `trend-down`, `trend-up`, `ttl`, `v`, `vcard`, `vd`, `vgrid`, `vh`, `visit`, `vlist`, `vo`, `vt`, `who`, `whoami`, `why`, `wide`

## Agreed changes from the original (requested by the user)
| Step | Change |
|---|---|
| 9 | Medical History: only **Visit history** asks "Why are you opening …'s visit history?". Client overview, Care plan, Prescription changes and Access log open straight away. Every view is still logged (blank reason when nothing was asked). Side note now reads "Opening Visit history asks for your reason. Every view is logged with your name and the time." |
| 9 | Access log: every new entry records **where it was opened from**: the **suburb** (nearest place to the browser's location, or "Suburb not shared") and the **device and browser** (e.g. "Windows PC · Chrome"). No IP address is kept. New "Where from" column in the log table (seed entries show "–"), `suburb` and `device` columns in the CSV, and the gate text mentions "where you opened it from". |
