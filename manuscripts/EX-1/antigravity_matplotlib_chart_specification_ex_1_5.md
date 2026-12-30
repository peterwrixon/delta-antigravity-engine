# Antigravity Matplotlib Chart Specification — `EX-1-5`
**Document Suite v1.1 | Model v0.6.0 (79 of 79 Automated Verification Checks Passing)**

## Asset Inventory for `EX-1-5`
1. **Page 1 Visual (Reused Existing Asset):** `pp1_fig5_ledger2_prevention.png` — **Do not regenerate.** Reuse directly from `outputs/locked_tables/charts/pp1_fig5_ledger2_prevention.png`.
2. **Page 2 Visual (New Asset to Build):** `ex1_5_hub_waves_and_estate_taper.png` — Specification below.

---

## Target Output File
- **Filename:** `ex1_5_hub_waves_and_estate_taper.png`
- **Resolution:** `300 DPI`
- **Canvas Size:** `12.0 in × 5.4 in` (`3600 × 1620 px`)
- **Background:** Plain `#FFFFFF` (white), no outer border box
- **Font Family:** `DejaVu Sans` (or `Inter` / `Arial` if installed in Antigravity runtime)

## Project DELTA Accessible Palette
- **Primary Navy (`NAVY`):** `#1B365D` (State Core Spaces; Wave 1 / primary headers)
- **Teal (`TEAL`):** `#008080` (Civic SME / FE Incubators; Tier 2 Free Overflow)
- **Amber (`AMBER`):** `#D97706` (Commercial Flex-Lease Buffer; T+15m Auto-Release highlight)
- **Burgundy (`BURGUNDY`):** `#8B1E3F` (Zero-stranded-asset milestone / £150/mo limit callout)
- **Slate Grey (`SLATE`):** `#4A5568` (Buffer blocks, axis labels, subtitles)
- **Light Grey (`LIGHT_GREY`):** `#E2E8F0` (Subtle horizontal gridlines, 1-hr reset buffers)

---

## Layout Architecture: Two-Panel Horizontal Grid (`gridspec`, `width_ratios=[1.0, 1.25]`, `wspace=0.28`)

### Global Header and Footer
- **Suptitle (top-left aligned, `x=0.04, y=0.96`, bold 13 pt, `NAVY`):**
  `Voluntary Library-Standard Employment Hubs: Daily Wave Schedule and 10-Year Estate Taper`
- **Subtitle (`x=0.04, y=0.915`, regular 9.5 pt, `SLATE`):**
  `Three 4-hour daily waves with Two-Tier booking (Panel A) and Core-and-Flex spaces with zero stranded buildings (Panel B)`
- **Footer Source Line (`x=0.04, y=0.02`, regular 8 pt, `SLATE`, wrapped <= 110 chars per line, zero raw repo paths):**
  `Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Section 3.3 and Table 3.2.`

---

### Panel A (Left): Daily 4-Hour Wave Schedule and Two-Tier Booking Engine
- **Panel Title (bold 10.5 pt, `NAVY`, left-aligned):**
  `A. Daily 4-Hour Waves (Mon–Sat) and Two-Tier Booking`
- **Visual Design:** Clean horizontal timeline / schematic Gantt diagram (no dual axes; `ax.spines['top','right','left'].set_visible(False)`).
- **X-Axis:** Time of day from `08:00` to `22:00` (`ticks=[8, 12, 13, 17, 18, 22]`, formatted `08:00`, `12:00`, `13:00`, `17:00`, `18:00`, `22:00`, 8.5 pt).
- **Y-Axis:** Hidden ticks; two clean horizontal bands:
  - **Upper Band (`y=1.35`, height `0.55`) — Daily Shift Waves:**
    - `08:00–12:00`: `NAVY` rounded bar, white bold text `Wave 1: Morning\n(4 hrs | £15)`
    - `12:00–13:00`: `LIGHT_GREY` bar, dark grey vertical/compact text `1h\nReset`
    - `13:00–17:00`: `NAVY` rounded bar, white bold text `Wave 2: Afternoon\n(4 hrs | £15)`
    - `17:00–18:00`: `LIGHT_GREY` bar, dark grey text `1h\nReset`
    - `18:00–22:00`: `NAVY` rounded bar, white bold text `Wave 3: Evening\n(4 hrs | £15)`
  - **Lower Band (`y=0.25`, height `0.75`) — Two-Tier Booking Engine Callout Cards (side-by-side clean boxes):**
    - **Left Box (`x=8.0` to `14.7`, border `BURGUNDY`, light tint `#FDF2F4`):**
      - Bold header (`BURGUNDY`, 8.5 pt): `Tier 1: Priority Paid Tokens`
      - Body (8 pt, `#1A202C`): `• 10 tokens/month (£150/mo limit)\n• Exclusive booking T-14d to T-24h\n• + Cross-zone Hub travel (£0.2bn/yr)`
    - **Right Box (`x=15.3` to `22.0`, border `TEAL`, light tint `#F0FDFA`):**
      - Bold header (`TEAL`, 8.5 pt): `Tier 2: Free Overflow Desks`
      - Body (8 pt, `#1A202C`): `• Unlimited free study (Session 11+)\n• T-24h standby desk release\n• T+15m NFC auto-release (08:15/13:15/18:15)`
- **Anti-Overlap Rule (Panel A):** Maintain `ylim(-0.05, 2.25)` so upper wave bars and lower booking boxes have generous vertical whitespace (`>= 0.30` units).

---

### Panel B (Right): 10-Year Core-and-Flex Estate Trajectory (`RP-1` Table 3.2)
- **Panel Title (bold 10.5 pt, `NAVY`, left-aligned):**
  `B. 10-Year Core-and-Flex Estate Trajectory (000s Spaces)`
- **Chart Type:** Stacked bar chart (single Y-axis: `Physical Study Spaces (Thousands)`, `0` to `280`, gridlines every `50`, `ax.spines['top','right'].set_visible(False)`).
- **Exact Data Array (`RP-1` Table 3.2, Years 1 to 10):**
  - `years = ['Yr 1', 'Yr 2', 'Yr 3', 'Yr 4', 'Yr 5', 'Yr 6', 'Yr 7', 'Yr 8', 'Yr 9', 'Yr 10']`
  - `state_core = [45.0, 90.0, 135.0, 165.0, 180.0, 180.0, 170.0, 160.0, 155.0, 150.0]` (`NAVY`, label: `Active State Core Spaces (4.2 m²/space)`)
  - `flex_lease = [205.0, 162.5, 117.5, 72.5, 37.5, 15.0, 0.0, 0.0, 0.0, 0.0]` (`AMBER`, label: `Commercial Flex-Lease Buffer (Midpoint)`)
  - `civic_sme  = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 10.0, 20.0, 25.0, 30.0]` (`TEAL`, label: `Repurposed Civic SME and FE Incubators`)
  *(Note: Years 8–9 reflect RP-1 Table 3.2 ranges `155k–160k` State Core and `20k–25k` Civic SME/FE Incubators; totals remain constant at `180k` permanent Core spaces from Year 5 onwards.)*
- **Direct Annotations and Anti-Overlap Rules (Panel B):**
  - Place legend cleanly at top-right inside panel (`frameon=False`, 8 pt, `ncol=1`, `loc='upper right'`, ensuring `ylim(0, 295)` leaves clear headroom above Year 1's `250k` bar).
  - **Callout 1 (Year 4–5 CapEx Sunset):** Vertical subtle dashed line at `x=3.5` (between Yr 4 and Yr 5) with concise label at `y=240`: `Yr 4: Retrofit CapEx ends\n(180k Core = 756,000 m²)` (`SLATE`, 7.5 pt, `ha='center'`).
  - **Callout 2 (Year 7 Flex-Lease Exit):** Arrow pointing to top of Yr 7 bar (`x=6, y=180`) from `xytext=(6.0, 218)`: `Yr 7: Flex-leases\nhit £0` (`AMBER`, bold 8 pt, `ha='center'`).
  - **Callout 3 (Year 10 Equilibrium):** Arrow pointing to Yr 10 teal segment (`x=9, y=165`) from `xytext=(8.6, 215)`: `Yr 10: 150k Hub +\n30k Civic/FE bays` (`TEAL`, bold 8 pt, `ha='center'`).
  - **Bar Value Labels:** Suppress interior segment labels for any segment `< 25k` to prevent text collisions; display crisp white centered integers (`45`, `90`, `135`, `165`, `180`, `180`, `170`, `160`, `155`, `150` on `NAVY`; `205`, `163`, `118`, `73`, `38` on `AMBER`; `30` on Yr 10 `TEAL`).
- **Verification Check:** Confirm zero overlapping text boxes at `300 DPI` using `plt.subplots_adjust(left=0.04, right=0.98, top=0.84, bottom=0.14)` before saving with `dpi=300`.