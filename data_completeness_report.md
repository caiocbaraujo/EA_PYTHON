# Data Completeness Report

This report analyzes data completeness across multiple directories.

**Completeness Criteria:**
A day is considered **complete** if:
- All 4 file types are present (DADOS_RADAR_IBOV, DADOS_DI_QUANT, DADOS_VOLVOL, EA_GLOBAL)
- Each file contains data starting at or before **9:30 AM** (to account for market opening delays)
- Each file contains data ending at or after **18:00 PM (6 PM)**

This ensures the database will have complete trading day coverage from market open to close.

## Summary

- **Total unique dates found**: 15
- **Dates with complete data (all file types)**: 5

- **metalogs_base2**: 3 complete days
- **Files-Dados-EA Global_Fernandes**: 1 complete days
- **metalogs_updated**: 5 complete days
- **dados_antigos**: 0 complete days
- **metalogs**: 1 complete days

---

## Directory: `metalogs_base2`

### Complete Days (9 AM - 18 PM)

| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |
|------|------------------|-----------------|--------------|-----------|--------|
| 2025.12.02 | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:11-18:33) | ✓ Complete |
| 2025.12.03 | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:12-18:31) | ✓ Complete |
| 2025.12.09 | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:05-18:31) | ✓ Complete |
| 2025.11.25 | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:55-11:36) | ✗ Incomplete |
| 2025.11.26 | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:24) | ✗ Incomplete |
| 2025.11.27 | ✗ (10:27-18:31) | ✗ (10:26-18:31) | ✗ (10:26-18:31) | ✗ (10:25-18:31) | ✗ Incomplete |
| 2025.11.28 | ✓ (09:01-18:31) | ✓ (09:01-19:30) | ✓ (09:01-18:31) | ✗ (10:05-16:24) | ✗ Incomplete |
| 2025.12.01 | ✗ (19:30-19:30) | ✗ (19:30-19:30) | ✗ (19:30-19:30) | ✗ (10:54-18:21) | ✗ Incomplete |
| 2025.12.04 | ✓ (09:02-18:31) | ✓ (09:02-18:31) | ✓ (09:02-18:31) | Missing | ✗ Incomplete |
| 2025.12.10 | ✗ (06:00-06:00) | ✗ (06:00-06:00) | ✗ (06:00-06:00) | Missing | ✗ Incomplete |
| 2025.12.11 | ✗ (09:44-09:56) | ✗ (09:44-09:56) | ✗ (09:44-09:56) | ✗ (09:51-09:56) | ✗ Incomplete |

**Summary for metalogs_base2:**
- Complete days: 3
- Incomplete days: 8

---

## Directory: `Files-Dados-EA Global_Fernandes`

### Complete Days (9 AM - 18 PM)

| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |
|------|------------------|-----------------|--------------|-----------|--------|
| 2025.12.02 | ✓ (09:02-18:33) | ✓ (09:02-18:33) | ✓ (09:02-18:33) | ✓ (09:11-18:33) | ✓ Complete |
| 2025.11.25 | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:55-11:36) | ✗ Incomplete |
| 2025.11.26 | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:24) | ✗ Incomplete |
| 2025.11.27 | ✗ (10:27-18:31) | ✗ (10:26-18:31) | ✗ (10:26-18:31) | ✗ (10:25-18:31) | ✗ Incomplete |
| 2025.11.28 | ✓ (09:01-18:31) | ✓ (09:01-19:30) | ✓ (09:01-18:31) | ✗ (10:05-16:24) | ✗ Incomplete |
| 2025.12.01 | ✗ (10:54-18:34) | ✗ (10:54-18:34) | ✗ (10:54-18:34) | ✗ (10:54-18:21) | ✗ Incomplete |
| 2025.12.08 | ✗ (13:55-15:20) | ✗ (13:55-15:20) | ✗ (13:55-15:20) | ✗ (14:13-15:20) | ✗ Incomplete |
| 2025.12.09 | ✗ (10:29-18:31) | ✗ (10:29-18:31) | ✗ (10:29-18:31) | ✗ (10:53-18:31) | ✗ Incomplete |
| 2025.12.10 | ✗ (10:42-18:18) | ✗ (10:42-18:18) | ✗ (10:42-18:18) | ✗ (10:47-18:18) | ✗ Incomplete |

**Summary for Files-Dados-EA Global_Fernandes:**
- Complete days: 1
- Incomplete days: 8

---

## Directory: `metalogs_updated`

### Complete Days (9 AM - 18 PM)

| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |
|------|------------------|-----------------|--------------|-----------|--------|
| 2025.12.02 | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:11-18:33) | ✓ Complete |
| 2025.12.03 | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:02-19:30) | ✓ (09:12-18:31) | ✓ Complete |
| 2025.12.09 | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:05-18:31) | ✓ Complete |
| 2025.12.12 | ✓ (09:02-20:53) | ✓ (09:02-20:53) | ✓ (09:02-20:53) | ✓ (09:03-20:53) | ✓ Complete |
| 2025.12.15 | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:03-19:30) | ✓ (09:04-18:31) | ✓ Complete |
| 2025.11.25 | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:55-11:36) | ✗ Incomplete |
| 2025.11.26 | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:24) | ✗ Incomplete |
| 2025.11.27 | ✗ (10:27-18:31) | ✗ (10:26-18:31) | ✗ (10:26-18:31) | ✗ (10:25-18:31) | ✗ Incomplete |
| 2025.11.28 | ✓ (09:01-18:31) | ✓ (09:01-19:30) | ✓ (09:01-18:31) | ✗ (10:05-16:24) | ✗ Incomplete |
| 2025.12.01 | ✗ (19:30-19:30) | ✗ (19:30-19:30) | ✗ (19:30-19:30) | ✗ (10:54-18:21) | ✗ Incomplete |
| 2025.12.04 | ✓ (09:02-18:31) | ✓ (09:02-18:31) | ✓ (09:02-18:31) | Missing | ✗ Incomplete |
| 2025.12.10 | ✗ (06:00-06:00) | ✗ (06:00-06:00) | ✗ (06:00-06:00) | Missing | ✗ Incomplete |
| 2025.12.11 | ✗ (09:57-08:59) | ✗ (09:57-08:59) | ✗ (09:57-08:59) | ✗ (09:57-18:31) | ✗ Incomplete |
| 2025.12.16 | ✗ (09:09-16:13) | ✗ (09:09-16:13) | ✗ (09:09-16:13) | ✗ (09:09-16:13) | ✗ Incomplete |

**Summary for metalogs_updated:**
- Complete days: 5
- Incomplete days: 9

---

## Directory: `dados_antigos`

### Complete Days (9 AM - 18 PM)

| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |
|------|------------------|-----------------|--------------|-----------|--------|
| 2025.11.28 | ✓ (09:01-18:31) | ✓ (09:01-19:30) | ✓ (09:01-18:31) | ✗ (10:05-16:24) | ✗ Incomplete |
| 2025.12.01 | ✗ (10:57-18:34) | ✗ (10:57-18:34) | ✗ (11:03-18:34) | ✗ (11:05-18:34) | ✗ Incomplete |

**Summary for dados_antigos:**
- Complete days: 0
- Incomplete days: 2

---

## Directory: `metalogs`

### Complete Days (9 AM - 18 PM)

| Date | DADOS_RADAR_IBOV | DADOS_DI_QUANT | DADOS_VOLVOL | EA_GLOBAL | Status |
|------|------------------|-----------------|--------------|-----------|--------|
| 2025.12.02 | ✓ (09:02-18:33) | ✓ (09:02-18:33) | ✓ (09:02-18:33) | ✓ (09:11-18:33) | ✓ Complete |
| 2025.11.25 | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:53-11:36) | ✗ (10:55-11:36) | ✗ Incomplete |
| 2025.11.26 | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:26) | ✗ (11:37-10:24) | ✗ Incomplete |
| 2025.11.27 | ✗ (10:27-18:31) | ✗ (10:26-18:31) | ✗ (10:26-18:31) | ✗ (10:25-18:31) | ✗ Incomplete |
| 2025.11.28 | ✓ (09:01-18:31) | ✓ (09:01-19:30) | ✓ (09:01-18:31) | ✗ (10:05-16:24) | ✗ Incomplete |
| 2025.12.01 | ✗ (10:54-18:34) | ✗ (10:54-18:34) | ✗ (10:54-18:34) | ✗ (10:54-18:21) | ✗ Incomplete |

**Summary for metalogs:**
- Complete days: 1
- Incomplete days: 5

---

## Cross-Directory Comparison

### Dates Available in Each Directory

| Date | metalogs_base2 | Files-Dados-EA Global_Fernandes | metalogs_updated | dados_antigos | metalogs |
|------|---|---|---|---|---|
| 2025.11.25 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | Not found | ✗ Incomplete |
| 2025.11.26 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | Not found | ✗ Incomplete |
| 2025.11.27 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | Not found | ✗ Incomplete |
| 2025.11.28 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete |
| 2025.12.01 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete |
| 2025.12.02 | ✓ Complete | ✓ Complete | ✓ Complete | Not found | ✓ Complete |
| 2025.12.03 | ✓ Complete | Not found | ✓ Complete | Not found | Not found |
| 2025.12.04 | ✗ Incomplete | Not found | ✗ Incomplete | Not found | Not found |
| 2025.12.08 | Not found | ✗ Incomplete | Not found | Not found | Not found |
| 2025.12.09 | ✓ Complete | ✗ Incomplete | ✓ Complete | Not found | Not found |
| 2025.12.10 | ✗ Incomplete | ✗ Incomplete | ✗ Incomplete | Not found | Not found |
| 2025.12.11 | ✗ Incomplete | Not found | ✗ Incomplete | Not found | Not found |
| 2025.12.12 | Not found | Not found | ✓ Complete | Not found | Not found |
| 2025.12.15 | Not found | Not found | ✓ Complete | Not found | Not found |
| 2025.12.16 | Not found | Not found | ✗ Incomplete | Not found | Not found |

### Recommended Data Source

For building a database with complete data (9 AM - 18 PM), use the following priority:

1. **First choice**: Use dates marked as '✓ Complete' from any directory
2. **Cross-reference**: Compare complete dates across directories to ensure consistency
3. **Missing data**: For incomplete dates, check if other directories have complete versions
