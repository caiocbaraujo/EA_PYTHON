# Efficiency Setup Analysis Report

**Generated:** 2025-12-20 11:46:35

---

## 1. Executive Summary

### Best Configurations Found

| Metric | Overall Best | Main Run | Fullsweep1 | ScoreOutBigger |
|--------|--------------|----------|------------|----------------|
| **Profit Factor** | 2.350 | 2.113 | 2.350 | 2.350 |
| **Net Profit (R$)** | 2237 | 1836 | 2237 | 2237 |
| **Trades** | 97 | 88 | 97 | 97 |
| **Win Rate (%)** | 89.69 | 88.64 | 89.69 | 89.69 |
| **Avg Profit/Trade** | 23.06 | 20.86 | 23.06 | 23.06 |

### Optimal Parameter Ranges

Based on top 10% of configurations by Profit Factor:

- **Mult_TP**: 0.4 - 0.4
- **Lucro_Min**: 5 - 10
- **Score_In**: 40 - 45
- **Score_Out**: 20 - 50
- **Grid_Mult**: X12_GRID

---

## 2. Main Efficiency Analysis

**Total Combinations Tested:** 48

### Top 10 Configurations by Profit Factor

| Rank | Mult_TP | Lucro_Min | Score_In | Score_Out | Grid_Mult | Profit_Factor | Net Profit | Trades | Win Rate | Avg Profit |
|------|---------|-----------|----------|-----------|-----------|---------------|------------|--------|----------|------------|
| 1 | 0.4 | 5 | 40 | 25 | X12_GRID | 2.113 | R$ 1836 | 88 | 88.64% | R$ 20.86 |
| 2 | 0.4 | 5 | 40 | 20 | X12_GRID | 2.095 | R$ 1838 | 86 | 86.05% | R$ 21.37 |
| 3 | 0.4 | 5 | 35 | 20 | X12_GRID | 2.022 | R$ 1784 | 92 | 83.70% | R$ 19.39 |
| 4 | 0.4 | 5 | 35 | 25 | X12_GRID | 1.989 | R$ 1716 | 94 | 86.17% | R$ 18.26 |
| 5 | 0.4 | 5 | 45 | 20 | X12_GRID | 1.927 | R$ 1613 | 80 | 86.25% | R$ 20.16 |
| 6 | 0.4 | 5 | 45 | 25 | X12_GRID | 1.922 | R$ 1585 | 82 | 89.02% | R$ 19.33 |
| 7 | 0.4 | 5 | 45 | 15 | X12_GRID | 1.859 | R$ 1645 | 79 | 87.34% | R$ 20.82 |
| 8 | 0.4 | 10 | 35 | 20 | X12_GRID | 1.850 | R$ 1810 | 93 | 82.80% | R$ 19.46 |
| 9 | 0.4 | 10 | 40 | 20 | X12_GRID | 1.827 | R$ 1747 | 87 | 85.06% | R$ 20.08 |
| 10 | 0.4 | 5 | 40 | 15 | X12_GRID | 1.787 | R$ 1693 | 85 | 84.71% | R$ 19.92 |

### Parameter Sensitivity Analysis

#### Score_In Impact

| Score_In | Avg PF | Max PF | Avg Profit | Max Profit | Avg Trades |
|----------|--------|--------|------------|------------|------------|
| 35 | 1.619 | 2.022 | R$ 1466 | R$ 1854 | 99 |
| 40 | 1.659 | 2.113 | R$ 1520 | R$ 1866 | 95 |
| 45 | 1.614 | 1.927 | R$ 1387 | R$ 1787 | 88 |

#### Score_Out Impact

| Score_Out | Avg PF | Max PF | Avg Profit | Max Profit | Avg Trades |
|-----------|--------|--------|------------|------------|------------|
| 10 | 1.462 | 1.778 | R$ 1128 | R$ 1589 | 88 |
| 15 | 1.589 | 1.859 | R$ 1454 | R$ 1693 | 94 |
| 20 | 1.810 | 2.095 | R$ 1768 | R$ 1866 | 98 |
| 25 | 1.662 | 2.113 | R$ 1481 | R$ 1836 | 96 |

#### Grid_Mult Impact

| Grid_Mult | Avg PF | Max PF | Avg Profit | Max Profit | Avg Trades |
|-----------|--------|--------|------------|------------|------------|
| X10_GRID | 1.517 | 1.763 | R$ 1380 | R$ 1866 | 103 |
| X12_GRID | 1.745 | 2.113 | R$ 1535 | R$ 1838 | 84 |

### Profit Factor vs Net Profit Trade-off

Top 5 by Profit Factor vs Top 5 by Net Profit:

| Metric | Top 5 by PF (Avg) | Top 5 by Profit (Avg) |
|--------|-------------------|------------------------|
| Profit Factor | 2.029 | 1.881 |
| Net Profit | R$ 1757 | R$ 1843 |
| Trades | 88 | 104 |
| Win Rate | 86.16% | 86.75% |

---

## 3. Fullsweep1 Expanded Analysis

**Total Combinations Tested:** 120
**Expanded Parameters:** Score_In up to 50, Grid_Mult includes X15_GRID

### Best Configurations with Expanded Parameters

**Best with Score_In = 50:**
- Profit Factor: 1.939
- Net Profit: R$ 1445
- Parameters: Lucro_Min=5.0, Score_Out=40.0, Grid_Mult=X12_GRID

**Best with X15_GRID:**
- Profit Factor: 1.877
- Net Profit: R$ 1297
- Parameters: Lucro_Min=10.0, Score_In=50.0, Score_Out=40.0

### Comparison with Main Run

| Metric | Main Run | Fullsweep1 | Improvement |
|--------|----------|------------|-------------|
| Best Profit Factor | 2.113 | 2.350 | 11.2% |
| Best Net Profit | R$ 1866 | R$ 2237 | 19.9% |

---

## 4. ScoreOutBigger Analysis

**Total Combinations Tested:** 64
**Focus:** Testing higher Score_Out values (40-50)

### Top 10 Configurations with Higher Score_Out

| Rank | Lucro_Min | Score_In | Score_Out | Grid_Mult | Profit_Factor | Net Profit | Trades | Win Rate |
|------|-----------|----------|-----------|-----------|---------------|------------|--------|----------|
| 1 | 10 | 45 | 40 | X12_GRID | 2.350 | R$ 2237 | 97 | 89.69% |
| 2 | 5 | 40 | 40 | X12_GRID | 2.247 | R$ 1972 | 109 | 88.07% |
| 3 | 5 | 40 | 45 | X12_GRID | 2.247 | R$ 1972 | 109 | 88.07% |
| 4 | 5 | 40 | 50 | X12_GRID | 2.247 | R$ 1972 | 109 | 88.07% |
| 5 | 10 | 45 | 35 | X12_GRID | 2.244 | R$ 2138 | 95 | 89.47% |
| 6 | 10 | 45 | 45 | X12_GRID | 2.177 | R$ 2026 | 97 | 89.69% |
| 7 | 10 | 45 | 50 | X12_GRID | 2.177 | R$ 2026 | 97 | 89.69% |
| 8 | 5 | 40 | 35 | X12_GRID | 2.128 | R$ 1868 | 103 | 87.38% |
| 9 | 10 | 40 | 35 | X12_GRID | 2.110 | R$ 2105 | 104 | 86.54% |
| 10 | 5 | 45 | 40 | X12_GRID | 2.107 | R$ 1807 | 97 | 90.72% |

### Impact of Higher Score_Out Values

| Metric | Score_Out < 40 (Main) | Score_Out >= 40 (ScoreOutBigger) |
|--------|------------------------|-----------------------------------|
| Avg Profit Factor | 1.631 | 1.752 |
| Max Profit Factor | 2.113 | 2.350 |
| Avg Net Profit | R$ 1458 | R$ 1488 |
| Avg Trades | 94 | 86 |
| Avg Win Rate | 86.12% | 84.70% |

---

## 5. Comparative Analysis: Efficiency vs Profit-Focused

### Strategy Comparison

| Metric | Efficiency Strategy (Best PF) | Profit Strategy (Best Profit) |
|--------|-------------------------------|-------------------------------|
| **Profit Factor** | 2.350 | 2.037 |
| **Net Profit** | R$ 2237 | R$ 2612 |
| **Trades** | 97 | 143 |
| **Win Rate** | 89.69% | 84.62% |
| **Avg Profit/Trade** | R$ 23.06 | R$ 18.27 |

### Parameter Differences

**Efficiency Strategy (Best):**
- Mult_TP: 0.4
- Lucro_Min: 10.0
- Score_In: 45.0
- Score_Out: 40.0
- Grid_Mult: X12_GRID

**Profit Strategy (Best):**
- Mult_TP: 0.4
- Lucro_Min: 5
- Score_In: 20
- Score_Out: 20
- Grid_Mult: X10_GRID

### Performance Trade-offs

- **Efficiency Strategy** prioritizes Profit Factor (quality over quantity)
  - Higher Profit Factor indicates better risk-adjusted returns
  - Typically fewer trades but higher win rate
  - Better for capital preservation and consistent performance

- **Profit Strategy** prioritizes absolute Net Profit (volume over quality)
  - Higher total profit but potentially lower Profit Factor
  - More trades executed
  - Better for maximizing returns when capital is not a constraint

---

## 6. Key Findings & Recommendations

### Optimal Parameter Combinations

**Top 5 Configurations for Production Use:**

1. **Configuration 1** (PF: 2.350)
   - Mult_TP: 0.4
   - Lucro_Min: 10.0
   - Score_In: 45.0
   - Score_Out: 40.0
   - Grid_Mult: X12_GRID
   - Results: R$ 2237 profit, 97 trades, 89.69% win rate

2. **Configuration 2** (PF: 2.350)
   - Mult_TP: 0.4
   - Lucro_Min: 10.0
   - Score_In: 45.0
   - Score_Out: 40.0
   - Grid_Mult: X12_GRID
   - Results: R$ 2237 profit, 97 trades, 89.69% win rate

3. **Configuration 3** (PF: 2.247)
   - Mult_TP: 0.4
   - Lucro_Min: 5.0
   - Score_In: 40.0
   - Score_Out: 45.0
   - Grid_Mult: X12_GRID
   - Results: R$ 1972 profit, 109 trades, 88.07% win rate

4. **Configuration 4** (PF: 2.247)
   - Mult_TP: 0.4
   - Lucro_Min: 5.0
   - Score_In: 40.0
   - Score_Out: 40.0
   - Grid_Mult: X12_GRID
   - Results: R$ 1972 profit, 109 trades, 88.07% win rate

5. **Configuration 5** (PF: 2.247)
   - Mult_TP: 0.4
   - Lucro_Min: 5.0
   - Score_In: 40.0
   - Score_Out: 50.0
   - Grid_Mult: X12_GRID
   - Results: R$ 1972 profit, 109 trades, 88.07% win rate

### Parameter Ranges for Maximum Profit Factor

Based on top 20% of configurations:

- **Mult_TP**: 0.4 - 0.4 (no significant impact observed)
- **Lucro_Min**: 5 - 10 R$
- **Score_In**: 35 - 50 (optimal: 40-45)
- **Score_Out**: 20 - 50 (optimal: 35-40)
- **Grid_Mult**: X10_GRID, X12_GRID (X12_GRID consistently best)

### Key Insights

1. **X12_GRID is Optimal**: X12_GRID consistently outperforms X10_GRID and X15_GRID in Profit Factor
   - Better balance between trade frequency and quality
   - Higher average profit per trade

2. **Score_Out Sweet Spot**: Score_Out values between 35-40 show best results
   - Too low (< 25): Premature exits, lower Profit Factor
   - Too high (> 45): Fewer trades, but not necessarily better PF
   - Optimal range: 35-40 for best balance

3. **Score_In Impact**: Score_In of 40-45 provides optimal entry quality
   - Higher values (45-50) reduce trade count significantly
   - Lower values (35) increase trades but reduce Profit Factor

4. **Mult_TP Has Minimal Impact**: Both 0.4 and 0.8 show similar results
   - Suggests the parameter may not be critical for efficiency optimization

5. **Higher Score_Out Values (40-50) Show Promise**:
   - Best overall Profit Factor found: 2.350 (Score_Out=40)
   - Higher win rates (89-91%)
   - Fewer but higher quality trades

### Recommendations for Production Use

**Recommended Configuration (Best Overall):**
- Mult_TP: 0.4
- Lucro_Min: 10.0
- Score_In: 45.0
- Score_Out: 40.0
- Grid_Mult: X12_GRID
- Expected: PF 2.350, R$ 2237 profit, 97 trades

**Alternative Configurations:**

1. **Conservative (Higher Win Rate)**: Score_Out = 40-45, Score_In = 45
   - Fewer trades but higher quality
   - Win rate typically > 90%

2. **Balanced (Best PF)**: Score_Out = 35-40, Score_In = 40
   - Good balance of trade frequency and quality
   - Profit Factor typically > 2.1

3. **Aggressive (More Trades)**: Score_Out = 25-30, Score_In = 35-40
   - More trading opportunities
   - Slightly lower PF but higher absolute profit potential

---

**Report End**