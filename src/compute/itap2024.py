import numpy as np
import pandas as pd

import matplotlib.pyplot as plt
plt.rcParams['figure.dpi'] = 72

import scipy.interpolate as spintp
import scipy.integrate as spint

import sys, os, json

import pyocv, pyecm

dict_in = {
    'Battery Energy [MWh]': float(sys.argv[1]),
    'Battery Cost [S$/kWh]': float(sys.argv[2]),
    'Grid Electricity Cost [S$/kWh]': float(sys.argv[3]),
    'Number of Years for Cost Evaluation [yr]': int(sys.argv[4]),
}

solar_path = os.path.join('data-misc', 'itap2024', '20240601-IGS-Generation-Profile.csv')
df = pd.read_csv(
    solar_path, header=0, usecols=['Period', 'Solar Energy [kWh]'],
)
df['Time [h]'] = df['Period']*0.5 - 0.25
df['Solar Power [W]'] = df['Solar Energy [kWh]']/0.5*1e3
del df['Period'], df['Solar Energy [kWh]']
df_s = df

load_path = os.path.join('data-misc', 'itap2024', 'SRLP 2024.xlsx')
with pd.ExcelFile(load_path) as file:
    df = pd.read_excel(file, sheet_name='Sheet1', header=0)

df.rename(columns={2024: '2024'}, inplace=True)
df['Time [h]'] = np.arange(0.25, 23.76, 0.5)
df['Load Power [W]'] = df['2024']/sum(df['2024'])*1e3/0.5
df = df[['Time [h]', 'Load Power [W]']]
df_l = df

kwh_load = 15e3
kwh_solar = kwh_load

watt_load = df_l['Load Power [W]'].values*kwh_load
watt_solar = df_s['Solar Power [W]'].values/(sum(df_s['Solar Power [W]'])*0.5/1e3)*kwh_solar

# Nominal capacity: 2.9Ah
# Nominal energy: 2.9Ah*3.6V = 10Wh
ecm = pyecm.OCP_R0RC_V(param={
    'U- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
    'U+ [V]': pyocv.OCP(pyocv.nca801505_plett2015, u_z01=[4.4, 2.8]),
    'U_z01 [V]': [2.5, 4.2],
    'Qmax+ [Ah]': 3.296,
    'N/P': 0.9320,
    'R0 [mOhm]': 94.7,
    'R1 [mOhm]': 20.7,
    'tau1 [s]': 11.6,
    'z-ini': 0.9468,
    'z+ini': 0.1311,
    'I_R1ini [A]': 0.,
})
kwh_nom = 0.01

kwh_batt = dict_in['Battery Energy [MWh]']*1e3
batt_fac = kwh_batt/kwh_nom
z0 = 0.6
ocv = ecm.ocv
ecm.set_param(param={
    'z-ini': ocv.z2zn(z0),
    'z+ini': ocv.zn2zp(ocv.z2zn(z0)),
})
pdch = (lambda t: 0) if batt_fac <= 0 else spintp.interp1d(
    df_l['Time [h]']*3600, (watt_load - watt_solar)/batt_fac,
    kind='slinear', fill_value='extrapolate',
)
prot = [
    ['D', 'P', pdch, 24*3600, None],
    ['D', 'P', pdch, 24*3600, None],
]
sim = pyecm.Simulation(ecm)
sim.run_prot(prot)
sol = sim.sols[1]

pchg = -ecm.sol2dvar(sol, 'P-dch [W]')*batt_fac
t = (sol.t-sol.t[0])/3600
surp = spintp.interp1d(
    df_l['Time [h]'], watt_solar - watt_load, kind='slinear', fill_value='extrapolate'
)(t)
waste = spint.trapezoid(np.maximum(surp - pchg, 0), t)
grid = np.maximum(pchg - surp, 0)
buy = spint.trapezoid(grid, t)

ocv = ecm.ocv
z = ocv.zn2z(sol.y[0])
load = spintp.interp1d(
    df_l['Time [h]'], watt_load, kind='slinear', fill_value='extrapolate'
)(t)
solar = surp + load
solar_used = load - grid + pchg
df_out = pd.DataFrame({
    'Time [h]': t,
    'Load Demand [MW]': load/1e6,
    'Solar Power [MW]': solar/1e6,
    'Solar Utilized [MW]': solar_used/1e6,
    'Grid Power [MW]': grid/1e6,
    'Charge Power [MW]': pchg/1e6,
    'Cell Voltage [V]': sol.U,
    'State of Charge [%]': z*100,
})
outpath = os.path.join('data-misc', 'itap2024', 'out-time-series.csv')
df_out.to_csv(outpath)

kwh_cost_solar = 5*1e3/3
kwh_cost_batt = dict_in['Battery Cost [S$/kWh]']
kwh_cost_grid = dict_in['Grid Electricity Cost [S$/kWh]']
years = dict_in['Number of Years for Cost Evaluation [yr]']

cost = kwh_cost_batt*kwh_batt + kwh_cost_grid*(buy/1e3)*365*years
yr_cost = round(cost/years)

dict_out = {
    'Yearly Power Cost [S$]': yr_cost,
    'One-Off Battery Cost [S$]': round(kwh_cost_batt*kwh_batt),
    'Yearly Grid Electricity Cost [S$]': round(kwh_cost_grid*(buy/1e3)*365),
    'Solar Utilization [%]': (1 - (waste/1e3)/kwh_solar)*100,
}
with open(os.path.join('data-misc', 'itap2024', 'out-cost.json'), 'wt') as file:
    json.dump(dict_out, file)
    