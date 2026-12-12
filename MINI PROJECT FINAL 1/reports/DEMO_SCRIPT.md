# LIVE DEMONSTRATION SCRIPT
## EV Battery Health & Intelligence System (EV-BHIS)

**Demonstration Duration**: 3 to 5 Minutes  
**Target Audience**: Academic Evaluators & Project Examiners  

---

### Central Project Statement
> **"EV-BHIS is a machine-learning-based EV battery inspection system that estimates battery State of Health (SOH %), Remaining Useful Life (RUL in cycles), and Estimated Remaining Discharge Operating Time (minutes) from battery telemetry and presents the results through a diagnostic dashboard and automated inspection certificate."**

---

### Step 1: Dashboard Overview & Multi-Model Architecture (1 Minute)

1. Open `http://localhost:5173/` in the browser.
2. Point out the top **Multi-Model Intelligence Engine Banner**:
   > `Multi-Model Engine Active — Model 1 (SOH %), Model 2 (RUL cycles, EOL SOH <= 80%), Model 3 (Est. Discharge Time min).`
3. Highlight the 5 **Primary Intelligence Output Cards**:
   - **SOH (%)**: Present usable capacity relative to $Q_{ref} = 2.50$ Ah baseline.
   - **Health Grade**: Grade A ($\ge 90\%$), B ($80-89\%$), C ($70-79\%$), D ($60-69\%$), F ($< 60\%$).
   - **Remaining Useful Life (RUL)**: Remaining cycles to End-of-Life ($SOH \le 80.0\%$).
   - **Est. Remaining Discharge Time**: Minutes remaining in active discharge until $V \le 3.00$ V.
   - **Prediction Reliability**: Deterministic bounds rating (HIGH / MEDIUM / LOW).

---

### Step 2: Uploading Healthy Multi-Cycle File (1 Minute)

1. Navigate to `/inspections` and upload `data/demo/01_healthy_multicycle.csv`.
2. Click **"Analyze Battery Data"**.
3. **Observe Output**:
   - **SOH %**: `97.9%`
   - **Health Grade**: `Grade A`
   - **RUL**: `341 cycles`
   - **Est. Remaining Discharge Time**: `28.1 min`
   - **Reliability**: `HIGH`

---

### Step 3: Uploading Critical Degradation File (1 Minute)

1. Upload `data/demo/04_critical_multicycle.csv`.
2. Click **"Analyze Battery Data"**.
3. **Observe Output**:
   - **SOH %**: `51.1%`
   - **Health Grade**: `Grade F` (SOH $< 60.0\%$)
   - **RUL**: `0 cycles` (SOH is already below 80.0% EOL threshold)
   - Diagnostic alert generated recommending immediate battery replacement.

---

### Step 4: Uploading Single Discharge File & Demonstrating Distinction (1 Minute)

1. Upload `data/demo/06_eod_single.csv` (Single discharge reaching 3.00 V EOD cutoff).
2. Click **"Analyze Battery Data"**.
3. **Observe Output**:
   - **SOH**: `N/A` (with disclaimer: *"Single telemetry observation cannot calculate true capacity-fade SOH."*)
   - **RUL**: `N/A` (with disclaimer: *"Cycle-history degradation data required for RUL."*)
   - **Est. Remaining Discharge Time**: `0.0 min` (Reached 3.00 V cutoff).
   - **Health Grade**: `N/A` (NOT Grade F!).
4. **Verbal Script**:
   > *"Notice that reaching the 3.00 V EOD voltage cutoff does NOT cause Grade F. EOD means the battery finished its current discharge cycle. Health Grade comes strictly from capacity-fade SOH %."*

---

### Step 5: Automated PDF Certificate Generation (30 Seconds)

1. Click **"Generate Inspection Certificate"**.
2. The browser downloads `Battery_Health_Certificate_REF-XXXX.pdf`.
3. Open the PDF to showcase the formal inspection document featuring SOH %, Health Grade, RUL cycles, Est. Discharge Time, EOL threshold disclaimers, and model validation details.
