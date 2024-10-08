import numpy as np
import pandas as pd

import scipy.interpolate as spintp
import scipy.integrate as spint

import sys, os, json

import pyocv, pyecm


script_dir = os.path.dirname(__file__)

dict_in = {
    'Power Load Type': sys.argv[1],
    'Total Battery Energy [MWh]': float(sys.argv[2]),
    'Battery Life [yr]': int(sys.argv[3]),
    'Battery Unit Cost [S$/kWh]': float(sys.argv[4]),
    'Grid Electricity Rate [S$/kWh]': float(sys.argv[5]),
}
with open(os.path.join(script_dir, 'data-misc', 'itap2024', 'in-param.json'), 'wt') as file:
    json.dump(dict_in, file, indent=0)

solar_path = os.path.join(script_dir, 'data-misc', 'itap2024',
                          '20240601-IGS-Generation-Profile.csv')
df = pd.read_csv(
    solar_path, header=0, usecols=['Period', 'Solar Energy [kWh]'],
)
df['Time [h]'] = df['Period']*0.5 - 0.25
df['Solar Power [W]'] = df['Solar Energy [kWh]']/0.5*1e3
del df['Period'], df['Solar Energy [kWh]']
df_s = df

load_path = os.path.join(script_dir, 'data-misc', 'itap2024', 'SRLP 2024.xlsx')
with pd.ExcelFile(load_path) as file:
    df = pd.read_excel(file, sheet_name='Sheet1', header=0)

df.rename(columns={2024: '2024'}, inplace=True)
df['Time [h]'] = np.arange(0.25, 23.76, 0.5)
df['Load Power [W]'] = df['2024']/sum(df['2024'])*1e3/0.5
df = df[['Time [h]', 'Load Power [W]']]
df_l = df

load_path = os.path.join(script_dir, 'data-misc', 'itap2024',
                         'Consumption-hourly-8947665579-03-Sep-2024.csv')
df = pd.read_csv(load_path, header=0)
df['Date'] = df['Period'].apply(lambda s: s.split(' ')[0])
df.set_index(['Date'], inplace=True)
d = len(df.index.unique())
df['Time [h]'] = list(np.arange(0.25, 23.76, 0.5))*d
df['Load Power [W]'] = df['kW']*1e3

# This building has installed a PV system of capacity 280 kWac,
# and the recorded load profile is the net demand towards the grid,
# so we use solar data from elsewhere to approximately correct for this.
kWac = 280
df['Load Power [W]'] += np.tile(df_s['Solar Power [W]'], d)*kWac

df_l2 = df[['Time [h]', 'Load Power [W]']]

kwh_load = 10e3
kwh_solar = kwh_load

if dict_in['Power Load Type'] == 'res':
    df = df_l
elif dict_in['Power Load Type'] == 'ind':
    df = df_l2.loc['21/8/2024']
else:
    raise('No such "Load Profile" option: ' + dict_in['Load Profile'])

kwh = sum(df['Load Power [W]'])*0.5/1e3
watt_load = df['Load Power [W]'].values*(kwh_load/kwh)

kwh = sum(df_s['Solar Power [W]'])*0.5/1e3
watt_solar = df_s['Solar Power [W]'].values*(kwh_solar/kwh)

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
    'tau1 [s]': 93.5,
    'z-ini': 0.9468,
    'z+ini': 0.1311,
    'I_R1ini [A]': 0.,
})
kwh_nom = 0.01

kwh_batt = dict_in['Total Battery Energy [MWh]']*1e3
batt_fac = kwh_batt/kwh_nom
z0 = 0 if batt_fac <= 0 else 0.6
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

dt = 1/2
t_grid = np.arange(0, 24, dt)
t = (sol.t-sol.t[0])/3600

y = []
for yt in sol.y:
    y.append(spintp.interp1d(t, yt, kind='slinear', fill_value='extrapolate')(t_grid))
sol.y = np.array(y)

sol.I = spintp.interp1d(t, sol.I, kind='slinear', fill_value='extrapolate')(t_grid)
sol.t = sol.t[0] + t_grid*3600
sol.dvars = {}
sol.U = ecm.sol2dvar(sol, 'Uterm [V]')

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
# solar_uti = np.ones_like(solar)
solar_uti = np.zeros_like(solar)
ind = solar > 0
solar_uti[ind] = solar_used[ind]/solar[ind]
df_out = pd.DataFrame({
    'Time [h]': t,
    'Load Power [MW]': load/1e6,
    'Solar Power [MW]': solar/1e6,
    'Utilized Solar Power [MW]': solar_used/1e6,
    'Solar Utilization [%]': solar_uti*100,
    'Grid Power [MW]': grid/1e6,
    'Battery Charging Power [MW]': pchg/1e6,
    'Battery State of Charge [%]': z*100,
    'Battery Cell Voltage [V]': sol.U,
})
outpath = os.path.join(script_dir, 'data-misc', 'itap2024', 'out-time-series.csv')
df_out.to_csv(outpath)

kwh_cost_solar = 1.4e3*1.4 # S$940-1540 per kWp, 1kWac -> 1.4kWp
kwh_cost_batt = dict_in['Battery Unit Cost [S$/kWh]']
kwh_cost_grid = dict_in['Grid Electricity Rate [S$/kWh]']
years = dict_in['Battery Life [yr]']

cost = kwh_cost_batt*kwh_batt + kwh_cost_grid*(buy/1e3)*365*years
yr_cost = round(cost/years)

dict_out = {
    'Avg Solar Utilization [%]': (1 - (waste/1e3)/kwh_solar)*100,
    'One-Off Battery Cost [S$]': round(kwh_cost_batt*kwh_batt),
    'Yearly Grid Electricity Cost [S$]': round(kwh_cost_grid*(buy/1e3)*365),
    'Yearly Total Power Cost [S$]': yr_cost,
}
with open(os.path.join(script_dir, 'data-misc', 'itap2024', 'out-cost.json'), 'wt') as file:
    json.dump(dict_out, file, indent=0)
    