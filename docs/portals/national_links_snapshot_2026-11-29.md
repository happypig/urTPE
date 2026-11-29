# National-portal links: the 23 added on 2026-11-29, and the projects still missing one

This is a dated snapshot. It is not regenerated. It records the state of the payload after commit
`6a67faf` (`chore: nightly sweep rebuild (twur links added: 23)`), published on 2026-11-29. It belongs to
board item U10 / A9 (`inspections/optimization-part1.md`, openspec `a9-sweep-payload-publication`).

| Measure | Value |
|---|---|
| Projects in the payload | 677 |
| With a national-portal (`twur`) link before the commit | 627 |
| Added by the commit | 23 |
| With a link now | 650 |
| Still without a link | 27 |

Method. Section 1 compares `viewer/projects.data.js` at `6a67faf~1` and at `6a67faf`. A project is listed when
`links.twur` is absent in the first and present in the second. Section 2 lists every project whose
`links.twur` is absent at `6a67faf`. The class, the probe date and the next probe come from the sweep's
no-match ledger (`data/.link_cache/no_match_ledger.json`) as it stood after the 2026-11-29 sweep.
The ledger is outside git, so section 2 will drift as the sweep runs. Section 1 is fixed.

## 1. The 23 projects that gained a link

The link of a project is `https://twur.nlma.gov.tw/zh/urban/rebuild/view/<view id>`.

| # | District | Project | Implementer | View id |
|---|---|---|---|---|
| 1 | 中正區 | 中正區-永昌段五小段-248地號等47筆 | 泰基開發股份有限公司 | [1277](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1277) |
| 2 | 信義區 | 信義區-雅祥段一小段-599地號等22筆 | 國賓金建設股份有限公司 | [1278](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1278) |
| 3 | 內湖區 | 內湖區-文德段二小段-231-3地號等4筆 | 華和資產管理股份有限公司 | [1269](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1269) |
| 4 | 北投區 | 北投區-奇岩段五小段-615地號等5筆 | 力麒建設股份有限公司 | [1273](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1273) |
| 5 | 北投區 | 北投區-振興段四小段-166地號等7筆 | 捷峰開發股份有限公司 | [1290](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1290) |
| 6 | 北投區 | 北投區-桃源段四小段-111地號等2筆 | 臺北市北投區桃源段四小段111地號等2筆土地更新單元都市更新會 | [1264](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1264) |
| 7 | 北投區 | 北投區-立農段五小段-163-2地號等4筆 | 維正建設股份有限公司 | [1281](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1281) |
| 8 | 南港區 | 南港區-南港段一小段-366地號等21筆 | 首泰建設股份有限公司 | [81](https://twur.nlma.gov.tw/zh/urban/rebuild/view/81) |
| 9 | 南港區 | 南港區-南港段一小段-384地號等11筆 | 筑丰實業股份有限公司 | [82](https://twur.nlma.gov.tw/zh/urban/rebuild/view/82) |
| 10 | 南港區 | 南港區-南港段一小段-412-2地號等48筆 | 首泰建設股份有限公司 | [93](https://twur.nlma.gov.tw/zh/urban/rebuild/view/93) |
| 11 | 南港區 | 南港區-南港段一小段-527地號等4筆 | 正隆股份有限公司 | [69](https://twur.nlma.gov.tw/zh/urban/rebuild/view/69) |
| 12 | 南港區 | 南港區-南港段一小段-531-4地號等2筆 | 台灣肥料股份有限公司 | [58](https://twur.nlma.gov.tw/zh/urban/rebuild/view/58) |
| 13 | 南港區 | 南港區-南港段一小段-560地號等16筆 | 宏境建設股份有限公司 | [38](https://twur.nlma.gov.tw/zh/urban/rebuild/view/38) |
| 14 | 南港區 | 南港區-南港段一小段-619地號等6筆 | 元利建設企業股份有限公司 | [39](https://twur.nlma.gov.tw/zh/urban/rebuild/view/39) |
| 15 | 南港區 | 南港區-南港段四小段-566地號等1筆 | 南榮開發建築股份有限公司 | [252](https://twur.nlma.gov.tw/zh/urban/rebuild/view/252) |
| 16 | 士林區 | 士林區-光華段二小段-956地號等26筆 | 禾碩建設股份有限公司 | [1282](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1282) |
| 17 | 大同區 | 大同區-玉泉段二小段-452-2地號等83筆 | 忠泰建設股份有限公司 | [1283](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1283) |
| 18 | 大安區 | 大安區-通化段五小段-447地號等5筆 | 中國開發資產管理股份有限公司 | [1263](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1263) |
| 19 | 大安區 | 大安區-龍泉段一小段-217-7地號等21筆 | 耕薪都市更新股份有限公司 | [1288](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1288) |
| 20 | 松山區 | 松山區-寶清段一小段-51-13地號等1筆 | 將作建設股份有限公司 | [239](https://twur.nlma.gov.tw/zh/urban/rebuild/view/239) |
| 21 | 松山區 | 松山區-西松段二小段-54地號等9筆 | 順天建設股份有限公司 | [1276](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1276) |
| 22 | 萬華區 | 萬華區-福星段四小段-393-1地號等18筆 | 立詠建設股份有限公司 | [1289](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1289) |
| 23 | 萬華區 | 萬華區-萬華段二小段-894地號等22筆 | 欣聯建設開發股份有限公司 | [1268](https://twur.nlma.gov.tw/zh/urban/rebuild/view/1268) |

These 23 links were already in the per-project caches (`data/.link_cache/`) from the sweeps of
2026-11-28 and 2026-11-29. The rebuild only moved them into the payload. In the rebuild, 22 of the
23 projects also gained graph `nodes`. No other project changed, and `published_date`
(2026-11-19) and the counts (677 projects, 1,450 records) did not change.

## 2. The 27 projects that still have no link

Every one of the 27 has a ledger entry, so the sweep has searched each of them at least once.
The class tells what the city platform says about the project's cases. It does not prove that the
national portal lacks the project.

| Class | Meaning | Projects | The sweep |
|---|---|---|---|
| `has-approved` | At least one city case has an approved (已核定) outcome, but no national page matched. | 5 | Re-probes 14 days after the last probe. |
| `mixed/other` | No approved case, and not every case is rejected, withdrawn or lapsed (for example, under review). | 15 | Re-probes 14 days after the last probe. |
| `miss` | A search found nothing and no case classification is recorded. | 4 | Re-probes 14 days after the last probe. |
| `no-cases` | The project held no city case id when it was classified. | 2 | Re-probes 14 days after the last probe. |
| `never-approved` | Every case is rejected (駁回), withdrawn (撤回) or lapsed (失效). | 1 | Skips it, whatever the date. |

| # | District | Project | Implementer | Current approval | City cases | Class | Last probed | Next probe |
|---|---|---|---|---|---|---|---|---|
| 1 | 中山區 | 中山區-榮星段六小段-657地號等1筆 | 國泰建設股份有限公司 | 2023-02-16 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 2 | 中正區 | 中正區-福和段二小段-472-1地號等3筆 | 東南亞育樂股份有限公司 | 2024-07-29 | 2 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 3 | 信義區 | 信義區-信義段五小段-38地號等1筆 | 胥小蝶 | 2023-02-14 | 2 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 4 | 信義區 | 信義區-吳興一小段-330地號等43筆 | 欣偉傑建設股份有限公司 | 2021-09-15 | 2 | `no-cases`† | 2026-11-29 | 2026-12-13 |
| 5 | 信義區 | 信義區-犁和段二小段-261-4地號等8筆 | 新濠建設事業股份有限公司 | 2025-09-25 | 1 | `has-approved` | 2026-11-29 | 2026-12-13 |
| 6 | 信義區 | 信義區-犁和段二小段-302地號等8筆 | 崇偉開發建設股份有限公司 | 2025-08-18 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 7 | 信義區 | 信義區-雅祥段一小段-227-4地號等10筆 | 睿泰建設股份有限公司 | 2022-12-14 | 3 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 8 | 信義區 | 信義區-雅祥段四小段-97地號等16筆 | 北城建設開發股份有限公司 | 2026-11-18 | 1 | `miss` | 2026-11-26 | 2026-12-10 |
| 9 | 南港區 | 南港區-南港段一小段-520-2地號等18筆 | 聯勤建設實業股份有限公司 | 2009-09-07 | 3 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 10 | 南港區 | 南港區-南港段一小段-601地號等25筆 | 世展建設股份有限公司 | 2024-08-21 | 3 | `has-approved` | 2026-11-29 | 2026-12-13 |
| 11 | 大同區 | 大同區-大同段二小段-848地號等18筆 | 許育嘉 | 2023-11-08 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 12 | 大同區 | 大同區-大龍段二小段-15地號等2筆 | 尚志資產開發股份有限公司 | 2008-04-28 | 3 | `miss` | 2026-11-29 | 2026-12-13 |
| 13 | 大同區 | 大同區-市府段三小段-331地號等45筆 | 華泰商業銀行股份有限公司(委託人：華峰建設開發股份有限公司) | 2025-11-05 | 2 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 14 | 大同區 | 大同區-市府段二小段-426地號等41筆 | 三圓建設股份有限公司 | 2023-11-08 | 3 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 15 | 大同區 | 大同區-橋北段一小段-463-7地號等48筆 | 蕭辰澔 | 2025-06-19 | 1 | `miss` | 2026-11-29 | 2026-12-13 |
| 16 | 大同區 | 大同區-雙連段一小段-416-6地號等40筆 | 永德國際建設股份有限公司 | 2020-11-10 | 4 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 17 | 大安區 | 大安區-大安段三小段-243地號等15筆 | 精誠國際建設企業股份有限公司 | 2023-12-05 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 18 | 大安區 | 大安區-復興段一小段-3地號等2筆 | 中興電工機械股份有限公司 | 2020-07-30 | 4 | `no-cases`† | 2026-11-29 | 2026-12-13 |
| 19 | 大安區 | 大安區-復興段一小段-65地號等20筆 | 黃黎莎 | 2023-12-06 | 2 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 20 | 大安區 | 大安區-懷生段二小段-475地號等37筆 | 富邦建設股份有限公司 | 2024-03-05 | 2 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 21 | 大安區 | 大安區-瑞安段三小段-224-1地號等18筆 | 士林開發股份有限公司 | 2026-11-10 | 3 | `miss` | 2026-11-19 | 2026-12-03 |
| 22 | 大安區 | 大安區-金華段四小段-455-3地號等12筆 | 江陵機電股份有限公司 | 2026-06-30 | 2 | `has-approved` | 2026-11-29 | 2026-12-13 |
| 23 | 大安區 | 大安區-龍泉段一小段-534地號等16筆 | 高羅美惠 | 2024-08-13 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 24 | 松山區 | 松山區-寶清段二小段-155地號等24筆 | 泰鼎臨建設開發股份有限公司 | 2024-07-05 | 2 | `has-approved` | 2026-11-29 | 2026-12-13 |
| 25 | 松山區 | 松山區-延吉段三小段-727地號等2筆 | 亞昕國際開發股份有限公司 | 2026-03-31 | 1 | `mixed/other` | 2026-11-29 | 2026-12-13 |
| 26 | 松山區 | 松山區-敦化段二小段-449-12地號等28筆 | 金朋建設股份有限公司 | 2024-05-03 | 4 | `has-approved` | 2026-11-29 | 2026-12-13 |
| 27 | 松山區 | 松山區-民生段-140-9地號等3筆 | 蔡孟奇 | 2025-12-09 | 3 | `never-approved` | 2026-08-25 | never (the sweep skips this class) |

The class is the annotation stored in the ledger when the entry was last classified. The sweep does
not recompute it. A dagger (†) marks a class that the cache now contradicts.
2 of the 27 rows carry one: #4 (`no-cases`, but 2 city cases are held now); #18 (`no-cases`, but 4 city cases are held now).
Their class is stale. Treat it as unknown until a person re-classifies them.

**Re-classified on 2026-11-29 (evening).** Both rows are now `has-approved` in the ledger. The class was
measured with the rule of `scripts/explore_twurless_status.py` on the live city platform (`top.ashx`, 2 and 4
cases) and agrees with the cached case headers: each project has one approved case and one lapsed case. The
table above keeps the class as it stood after the 2026-11-29 sweep. The sweep's skip policy does not change:
only `never-approved` is skipped, so both projects stay on the 14-day re-probe. The ledger before the change
is saved as `ledger_backup_20261129/no_match_ledger.before-reclassify.json` in the archive root.

`Current approval` is the date of the project's current (現況) record in the gazette. `City cases` is
the number of city case ids in the project's cache. `Next probe` assumes the sweep's 14-day rule
(`DEFAULT_REPROBE_DAYS`, `scripts/fetch_remaining_national_portal.py`) and a sweep at 00:30.
A sweep stops at its deadline (03:30), so a project that is due may wait for a later night.
