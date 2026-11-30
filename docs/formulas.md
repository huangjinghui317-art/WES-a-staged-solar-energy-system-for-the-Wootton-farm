# Equations and model boundaries

All financial quantities are real AUD. Energy is kWh unless stated; climate results are t CO₂e. Equations below describe the implemented project calculations and the design-stage sizing examples. `energy/formulas.json` exposes the corresponding spreadsheet formulas without requiring Excel.

## 1. Common service demand

The inherited A2 allocation is:

$$L = H\left(f_r+\frac{f_{hw}}{COP}\right)+S_p+S_s.$$

With household baseline $H=9,199.989$, retained fraction $f_r=0.69$, hot-water allocation $f_{hw}=0.23$, $COP=3$, processing $S_p=2,795.237$ and service shed $S_s=208$, efficient demand is $L=10,056.5619$ kWh/year. These are aggregate scenario inputs, not an inference from the thermal images.

## 2. Annual PV and import reconstruction

For year $t\in\{1,\ldots,10\}$, solar options use:

$$G_t=G_1(1-d)^{t-1},\qquad G_1=8,250.662,\quad d=0.005.$$

Let $I_1$ be the inherited year-one import and $I_\Sigma$ the inherited A2 ten-year total. Reconstruct the annual series as:

$$\widetilde I_t=I_1+(t-1)\frac{I_\Sigma-10I_1}{45}.$$

Because $\sum_{t=1}^{10}(t-1)=45$, this preserves $\sum_t\widetilde I_t=I_\Sigma$. A3 adds control energy $E_c=3\times8,760/1,000=26.28$ kWh/year to B and C:

$$I_t=\widetilde I_t+E_c.$$

For B/C, exports are reconstructed as:

$$X_t=X_1+(G_t-G_1)+(\widetilde I_t-I_1).$$

For A, generation and exports are zero and there is no incremental controller load. This is an aggregate reconciliation, not a fresh hourly dispatch algorithm. For C, the inherited balance retains the A2 battery-loss allowance; do not infer a time-resolved battery schedule from this annual equation.

## 3. Discounted cost and inspection value

Annual net running cost and lifecycle present cost are:

$$O_t=p_iI_t-p_xX_t+C_s+C_{om},\qquad LCC=C_0+\sum_{t=1}^{10}\frac{O_t}{(1+r)^t}.$$

Base inputs: $p_i=0.35$, $p_x=0.05$ AUD/kWh; $C_s=438$ AUD/year; $r=0.05$. O&M is 100/172/272 AUD/year for A/B/C. An optional year-eight inverter stress adds $1,250/(1.05)^8$ to B.

If inspection and repair can restore a fraction $q$ of first-year PV, with a fraction $f$ self-consumed, the gross annual value is:

$$V(q,f)=G_1q\,[p_x(1-f)+p_if].$$

This supports a maintenance budget discussion. $q$ must come from engineering/operating evidence; it is not the CNN confidence or the heatmap's coloured area. The equation excludes the cost of access, diagnosis and repair, which must be subtracted for a net benefit.

## 4. Climate screening

$$C_{life}=C_{equipment}+C_{controls}+\frac{E_{survey}e_1}{1,000}+\sum_{t=1}^{10}\frac{I_te_t}{1,000}.$$

The one-off survey allowance is $E_{survey}=0.016$ kWh for solar options. Equipment-plus-controls allowances are 1.00/7.05/7.55 t CO₂e for A/B/C. Fixed-grid results use $e_t=0.78$ kg CO₂e/kWh. The declining-grid sensitivity uses:

$$e_t=0.78+(0.30-0.78)\frac{t-1}{9}.$$

Climate flows are undiscounted. Grouped equipment and end-of-life allowances support screening; they do not establish a product EPD, a full construction inventory or other impact categories.

## 5. Nine-case weighted selection

Each option has capital multipliers $1$, $1.10$, $1.15$. Added capital raises LCC by the same upfront amount; other scope, energy, carbon, delivery and reserve values remain unchanged.

For a lower-is-better criterion $j$:

$$s_{ij}=\frac{x_j^{max}-x_{ij}}{x_j^{max}-x_j^{min}}.$$

For backup, higher is better:

$$s_{ij}=\frac{x_{ij}-x_j^{min}}{x_j^{max}-x_j^{min}}.$$

$$S_i=\sum_jw_js_{ij},\qquad w=(0.35,0.20,0.10,0.10,0.15,0.10).$$

Order: LCC, climate, capital, imports, delivery, reserve. Normalise across all nine cases. The code assigns zero if a criterion has no range. Case 2.1 obtains approximately 0.723. Mandatory service requirements should be applied before preference scoring. The worksheet's original A2 four-criterion matrix is retained separately; it uses different weights and should not be confused with this six-criterion extension.

## 6. Electrical, thermal and pumping design examples

$$P_{DC}=12\times500/1,000=6\ \mathrm{kWp},\qquad DC/AC=6/4.8=1.25.$$

Cold open-circuit string voltage, with the magnitude of the negative voltage coefficient:

$$V_{oc,cold}=6(45.5)[1+0.0027(25-(-5))]=295.113\ \mathrm V.$$

Hot operating voltage:

$$V_{mp,hot}=6(38.3)[1-0.0035(70-25)]=193.6065\ \mathrm V.$$

Illustrative adjusted short-circuit current is $13.9\times1.25=17.375$ A. These calculations explain input checks; final design must use the selected equipment's temperature limits, voltage/current ratings and applicable connection requirements.

Hot-water recovery for a 200 L draw and 45°C rise:

$$Q=\frac{mc_p\Delta T}{3,600}=10.4675\ \mathrm{kWh_{thermal}},\qquad E=Q/COP.$$

At COP 3, $E=3.4892$ kWh electric. Water density is approximated as 1 kg/L. Pump input is:

$$P=\rho g\dot V H/\eta.$$

For 1.5 m³/h, 26 m head and wire-to-water efficiency 0.45, input is approximately 0.236 kW. These are sizing examples, distinct from measured annual duty.

Reserved outage service for a 5 kWh battery, 20% reserved energy, 90% round-trip efficiency and a 0.3 kW essential load is:

$$T=\frac{5\times0.20\times\sqrt{0.90}}{0.30}=3.1623\ \mathrm h.$$

This uses the reserved share, not the full battery capacity. Year-ten reserve applies the workbook's linear capacity-retention assumption. Battery interface and islanding capability are separate design requirements.

## 7. CNN probabilities and screening

For class logits $z_k$:

$$p_k=\frac{e^{z_k}}{\sum_je^{z_j}},\qquad p_{anom}=1-p_0.$$

The validation-selected flag is $p_{anom}\ge0.58$. Weighted cross-entropy is implemented with class weights $w_k=\sqrt{N/(5n_k)}$; PyTorch's default weighted-mean reduction normalises each batch by the sum of weights of its target labels.

$$Sensitivity=\frac{TP}{TP+FN},\qquad Specificity=\frac{TN}{TN+FP}.$$

Macro-F1 averages the five per-class F1 values equally. The Brier score is $N^{-1}\sum_i(p_{anom,i}-y_i)^2$ for the binary anomaly target.

## 8. Grad-CAM

For final activation channel $A^k$ and target logit $z_c$:

$$\alpha_k^c=\frac{1}{Z}\sum_{u,v}\frac{\partial z_c}{\partial A^k_{uv}},\qquad M^c=ReLU\left(\sum_k\alpha_k^cA^k\right).$$

Upsample $M^c$ from 10×6 to 40×24 by bilinear interpolation, then independently divide by its maximum for display. A zero map remains zero. The binary screen explanation targets $\log\sum_{k>0}\exp(z_k)-z_0$. Deletion controls and display transformations are detailed in `cv-methods.md`.

## 9. Simplified eight-scene solar geometry

For latitude $\phi=-32.32^\circ$, zero solar declination and apparent solar hour $t$, hour angle is $H=15^\circ(t-12)$. The world-space sun direction is:

$$\mathbf{s}=(-\sin H,-\sin\phi\cos H,\cos\phi\cos H).$$

Azimuth is `atan2(s_x,s_y)` and elevation is `asin(s_z)`. The code compares elevation to a synthetic azimuth-dependent horizon to illustrate visibility. It does not implement the full SPA, refraction, cloud, thermal response or real exposure calibration.
