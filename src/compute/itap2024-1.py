import json
import pyecm
import pyocv
import sys
import scipy.integrate as spint
import scipy.interpolate as spintp
import numpy as np
import pandas as pd
import pathlib

dict_in = {
    'Load Profile': sys.argv[1],
    'Battery Energy [MWh]': float(sys.argv[2]),
    'Battery Cost [S$/kWh]': float(sys.argv[3]),
    'Grid Electricity Cost [S$/kWh]': float(sys.argv[4]),
    'Number of Years for Cost Evaluation [yr]': int(sys.argv[5]),
}
inputFilepath_solar = pathlib.Path(sys.argv[6]).resolve()
inputFilepath_load = pathlib.Path(sys.argv[7]).resolve()
outputFilepath_cost = pathlib.Path(sys.argv[8]).resolve()
outputFilepath_timeseries = pathlib.Path(sys.argv[9]).resolve()

df_solar = pd.read_csv(
    inputFilepath_solar, header=0, usecols=['Period', 'Solar Energy [kWh]'],
)
df_solar['Time [h]'] = df_solar['Period']*0.5 - 0.25
df_solar['Solar Power [W]'] = df_solar['Solar Energy [kWh]']/0.5*1e3
del df_solar['Period'], df_solar['Solar Energy [kWh]']

if dict_in['Load Profile'] == '1':
    with pd.ExcelFile(inputFilepath_load) as file:
        df_load = pd.read_excel(file, sheet_name='Sheet1', header=0)
    df_load.rename(columns={2024: '2024'}, inplace=True)
    df_load['Time [h]'] = np.arange(0.25, 23.76, 0.5)
    df_load['Load Power [W]'] = df_load['2024']/sum(df_load['2024'])*1e3/0.5
    df_load = df_load[['Time [h]', 'Load Power [W]']]

elif dict_in['Load Profile'] == '2':
    df_load = pd.read_csv(inputFilepath_load, header=0)
    df_load['Date'] = df_load['Period'].apply(lambda s: s.split(' ')[0])
    df_load.set_index(['Date'], inplace=True)
    d = len(df_load.index.unique())
    df_load['Time [h]'] = list(np.arange(0.25, 23.76, 0.5))*d
    df_load['Load Power [W]'] = df_load['kW']*1e3

    # This building has installed a PV system of capacity 280 kWac,
    # and the recorded load profile is the net demand towards the grid,
    # so we use solar data from elsewhere to approximately correct for this.
    kWac = 280
    df_load['Load Power [W]'] += np.tile(df_solar['Solar Power [W]'], d)*kWac
    df_load = df_load[['Time [h]', 'Load Power [W]']]
    df_load = df_load.loc['21/8/2024']

else:
    raise ('No such "Load Profile" option: ' + dict_in['Load Profile'])

kwh_load = 15e3
kwh_solar = kwh_load

watt_load = df_load['Load Power [W]'].values*kwh_load
watt_solar = df_solar['Solar Power [W]'].values/(sum(df_solar['Solar Power [W]'])*0.5/1e3)*kwh_solar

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
    df_load['Time [h]']*3600, (watt_load - watt_solar)/batt_fac,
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
    df_load['Time [h]'], watt_solar - watt_load, kind='slinear', fill_value='extrapolate'
)(t)
waste = spint.trapezoid(np.maximum(surp - pchg, 0), t)
grid = np.maximum(pchg - surp, 0)
buy = spint.trapezoid(grid, t)

ocv = ecm.ocv
z = ocv.zn2z(sol.y[0])
load = spintp.interp1d(
    df_load['Time [h]'], watt_load, kind='slinear', fill_value='extrapolate'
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
df_out.to_csv(outputFilepath_timeseries, index=False)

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
with open(outputFilepath_cost, 'wt') as file:
    json.dump(dict_out, file)
