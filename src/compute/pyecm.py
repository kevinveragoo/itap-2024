import numpy as np
import matplotlib.pyplot as plt

import scipy.integrate as spint
import scipy.interpolate as spintp
import scipy.optimize as spopt

import scipy.constants as spcon
R = spcon.R
F = spcon.value('Faraday constant')
T0 = spcon.zero_Celsius + 25 # Room temperature in [K]

import os, pickle

import pyocv

from utilities import sec2t, logistic, logit, solve_lin_ode_concoeff_sca
from utilities import set_ax, AxPrePost
ax_legend_grid = AxPrePost(legend=True, grid=True)
ax_grid = AxPrePost(grid=True)
ax53_legend_grid = AxPrePost(figsize=[5, 3], legend=True, grid=True)
ax53_grid = AxPrePost(figsize=[5, 3], grid=True)


class P2BridgeECM:
    state_vars = [
        'z1-',
        'z1+',
        'z2-',
        'z2+',
    ]
    
    default_parameter_values = {
        'U1- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U1+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'U2- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U2+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'Qmax1- [Ah]': 1.1,
        'Qmax1+ [Ah]': 1.,
        'Qmax2- [Ah]': 1.1,
        'Qmax2+ [Ah]': 1.,
        'R1- [mOhm]': 133.*10,
        'R1+ [mOhm]': 133.*10,
        'R2- [mOhm]': 133.,
        'R2+ [mOhm]': 133.,
        'Re [mOhm]': 133*100.,
        'z1-ini': 0.85,
        'z1+ini': 0.05,
        'z2-ini': 0.85,
        'z2+ini': 0.05,
    }
    
    der_vars = {
        'U1- [V]': lambda v, p, z, I: p['U1- [V]'](z[0]),
        'U1+ [V]': lambda v, p, z, I: p['U1+ [V]'](z[1]),
        'U2- [V]': lambda v, p, z, I: p['U2- [V]'](z[2]),
        'U2+ [V]': lambda v, p, z, I: p['U2+ [V]'](z[3]),
        'U1ocv [V]': lambda v, p, z, I: v('U1+ [V]') - v('U1- [V]'),
        'U2ocv [V]': lambda v, p, z, I: v('U2+ [V]') - v('U2- [V]'),
        'Li1- [Ah]': lambda v, p, z, I: z[0]*p['Qmax1- [Ah]'],
        'Li1+ [Ah]': lambda v, p, z, I: z[1]*p['Qmax1+ [Ah]'],
        'Li2- [Ah]': lambda v, p, z, I: z[2]*p['Qmax2- [Ah]'],
        'Li2+ [Ah]': lambda v, p, z, I: z[3]*p['Qmax2+ [Ah]'],
        'Li- [Ah]': lambda v, p, z, I: v('Li1- [Ah]') + v('Li2- [Ah]'),
        'Li+ [Ah]': lambda v, p, z, I: v('Li1+ [Ah]') + v('Li2+ [Ah]'),
        'Li1 [Ah]': lambda v, p, z, I: v('Li1- [Ah]') + v('Li1+ [Ah]'),
        'Li2 [Ah]': lambda v, p, z, I: v('Li2- [Ah]') + v('Li2+ [Ah]'),
        'R1 [mOhm]': lambda v, p, z, I: p['R1- [mOhm]'] + p['R1+ [mOhm]'],
        'R2 [mOhm]': lambda v, p, z, I: p['R2- [mOhm]'] + p['R2+ [mOhm]'],
        'R- [mOhm]': lambda v, p, z, I: p['R1- [mOhm]'] + p['R2- [mOhm]'],
        'R+ [mOhm]': lambda v, p, z, I: p['R1+ [mOhm]'] + p['R2+ [mOhm]'],
        'Rsqaux [mOhm2]': lambda v, p, z, I: (
            p['Re [mOhm]']*(v('R- [mOhm]') + v('R+ [mOhm]'))
            + v('R- [mOhm]')*v('R+ [mOhm]')
        ),
        'I1- [A]': lambda v, p, z, I: (
            (p['Re [mOhm]']*(v('U2ocv [V]') - v('U1ocv [V]') - I*v('R2 [mOhm]')/1e3)
             + v('R+ [mOhm]')*(v('U1- [V]') - v('U2- [V]') - I*p['R2- [mOhm]']/1e3))
            / (v('Rsqaux [mOhm2]')/1e3)
        ),
        'I1+ [A]': lambda v, p, z, I: (
            (p['Re [mOhm]']*(v('U1ocv [V]') - v('U2ocv [V]') + I*v('R2 [mOhm]')/1e3)
             + v('R- [mOhm]')*(v('U1+ [V]') - v('U2+ [V]') + I*p['R2+ [mOhm]']/1e3))
            / (v('Rsqaux [mOhm2]')/1e3)
        ),
        'I2- [A]': lambda v, p, z, I: -I - v('I1- [A]'),
        'I2+ [A]': lambda v, p, z, I: I - v('I1+ [A]'),
        'Ut1- [V]': lambda v, p, z, I: (
            v('U1- [V]') - v('I1- [A]')*(p['R1- [mOhm]']/1e3)
        ),
        'Ut1+ [V]': lambda v, p, z, I: (
            v('U1+ [V]') - v('I1+ [A]')*(p['R1+ [mOhm]']/1e3)
        ),
        'Ut2- [V]': lambda v, p, z, I: (
            v('U2- [V]') - v('I2- [A]')*(p['R2- [mOhm]']/1e3)
        ),
        'Ut2+ [V]': lambda v, p, z, I: (
            v('U2+ [V]') - v('I2+ [A]')*(p['R2+ [mOhm]']/1e3)
        ),
        'Ut [V]': lambda v, p, z, I: v('Ut1+ [V]') - v('Ut1- [V]'),
        'Ue12 [V]': lambda v, p, z, I: v('Ut2- [V]') - v('Ut1- [V]'),
        'Ie12 [A]': lambda v, p, z, I: v('Ue12 [V]') / (p['Re [mOhm]']/1e3),
        'Rth [mOhm]': lambda v, p, z, I: ((
            p['Re [mOhm]']*v('R1 [mOhm]')*v('R2 [mOhm]')
            + v('R1 [mOhm]')*p['R2+ [mOhm]']*p['R2- [mOhm]']
            + v('R2 [mOhm]')*p['R1+ [mOhm]']*p['R1- [mOhm]']
        )/v('Rsqaux [mOhm2]')),
        'Uth [V]': lambda v, p, z, I: ((
            p['Re [mOhm]']*(v('U1ocv [V]')*v('R2 [mOhm]') + v('U2ocv [V]')*v('R1 [mOhm]'))
            + v('R- [mOhm]')*(v('U1+ [V]')*p['R2+ [mOhm]'] + v('U2+ [V]')*p['R1+ [mOhm]'])
            - v('R+ [mOhm]')*(v('U1- [V]')*p['R2- [mOhm]'] + v('U2- [V]')*p['R1- [mOhm]'])
        )/v('Rsqaux [mOhm2]')),
        'Li [Ah]': lambda v, p, z, I: (
            p['z1-ini']*p['Qmax1- [Ah]'] + p['z1+ini']*p['Qmax1+ [Ah]']
            + p['z2-ini']*p['Qmax2- [Ah]'] + p['z2+ini']*p['Qmax2+ [Ah]']
        ),
        # 'z2+': lambda v, p, z, I: (
        #     (v('Li [Ah]') - v('Li1 [Ah]') - v('Li2- [Ah]'))/p['Qmax2+ [Ah]']
        # ),
    }
    
    def __init__(self, param={}):
        self.param = self.default_parameter_values.copy()
        self.set_param(param)
        
    def set_param(self, param):
        for k, v in param.items():
            if k in self.param:
                self.param[k] = v
            else:
                raise Exception('Invalid parameter: ' + str(k))
                
    def zI2dvar(self, z, I, dv, dvars=None):
        if dvars is None:
            dvars = {}
        
        if dv not in dvars:
            v = lambda dv: self.zI2dvar(z, I, dv, dvars)
            dvars[dv] = self.der_vars[dv](v, self.param, z, I)
        
        return dvars[dv]
    
    def zI2dvar_all(self, z, I):
        dvars = {}
        return {k: self.zI2dvar(z, I, k, dvars) for k in self.der_vars}
    
    def getOCV(self, Ucut, z=None):
        if z is None:
            z = [self.param['z1-ini'], self.param['z1+ini'],
                 self.param['z2-ini'], self.param['z2+ini']]
            
        qn1 = self.param['Qmax1- [Ah]']
        qp1 = self.param['Qmax1+ [Ah]']
        ocv1 = pyocv.OCV(
            self.param['U1- [V]'], self.param['U1+ [V]'],
            r_n2p=qn1/qp1, znp=z[:2], u_z01=Ucut,
        )
        
        qn2 = self.param['Qmax2- [Ah]']
        qp2 = self.param['Qmax2+ [Ah]']
        ocv2 = pyocv.OCV(
            self.param['U2- [V]'], self.param['U2+ [V]'],
            r_n2p=qn2/qp2, znp=z[2:], u_z01=Ucut
        )
        
        return ocv1, ocv2
    
    def cellQmax(self, Ucut, z=None, Icut=None):
        ocv1, ocv2 = self.getOCV(Ucut=Ucut, z=z)
        
        qn1 = self.param['Qmax1- [Ah]']
        q1 = ocv1.cellQmax(qn1)
        
        qn2 = self.param['Qmax2- [Ah]']
        q2 = ocv2.cellQmax(qn2)

        if Icut is None:
            return q1, q2
        else:
            R1 = self.param['R1- [mOhm]'] + self.param['R1+ [mOhm]']
            R2 = self.param['R2- [mOhm]'] + self.param['R2+ [mOhm]']
            I1 = R2/(R1 + R2)*Icut
            I2 = R1/(R1 + R2)*Icut

            return ocv1.cellQmax(qn1, I1, R1/1e3), ocv2.cellQmax(qn2, I2, R2/1e3)
    
    def solve_ivp(self, t, infunc, z0=None, intype='I', Ucut=[-np.inf, np.inf], Icut=None,
                  zmap='logistic', rtol=1e-8, atol=1e-8, max_step=np.inf):
        if zmap is None:
            z2ztil = lambda z: z
            ztil2z = lambda ztil: ztil
            dztil_dz = lambda z: 1
        elif zmap == 'logistic':
            # Use logistic transform to prevent z's from exitting [0, 1]
            z2ztil = logit
            ztil2z = logistic
            dztil_dz = lambda z: 1/(z*(1 - z))
        else:
            raise Exception('Invalid zmap option: ' + str(zmap))
            
        if intype not in ['I', 'U']:
            raise Exception('Invalid intype option: ' + str(intype))
        
        if z0 is None:
            z0 = [self.param[(k + 'ini') if ' [' not in k else 'ini ['.join(k.split(' ['))]
                  for k in self.state_vars]
        z0 = np.array(z0)
            
        def U2I(z, U, dvars=None):
            if dvars is None:
                dvars = {}
            return (
                (self.zI2dvar(z, np.nan, 'Uth [V]', dvars) - U)
                /(self.zI2dvar(z, np.nan, 'Rth [mOhm]', dvars)/1e3)
            )
        
        def rhs(t, z):
            dvars = {}
            if intype == 'U':
                I = U2I(z, infunc(t), dvars)
            elif intype == 'I':
                I = infunc(t)
                
            I1n = self.zI2dvar(z, I, 'I1- [A]', dvars)
            I1p = self.zI2dvar(z, I, 'I1+ [A]', dvars)
            I2n = -I - I1n
            I2p = I - I1p
            return np.array([
                I1n/(self.param['Qmax1- [Ah]']*3600),
                I1p/(self.param['Qmax1+ [Ah]']*3600),
                I2n/(self.param['Qmax2- [Ah]']*3600),
                I2p/(self.param['Qmax2+ [Ah]']*3600),
            ])
        
        ztol = 1e-8
        def rhstil(t, ztil):
            assert (z2ztil(ztol/1e2) <= ztil).all() and (ztil <= z2ztil(1 - ztol/1e2)).all()
            z = ztil2z(ztil)
            return rhs(t, z)*dztil_dz(z)
        
        if (intype == 'U') and (Icut is not None):
            evts = [
                lambda t, ztil: U2I(ztil2z(ztil), infunc(t)) - Icut,
                lambda t, ztil: U2I(ztil2z(ztil), infunc(t)) - Icut,
            ]
        elif intype == 'I':
            evts = [
                lambda t, ztil: self.zI2dvar(ztil2z(ztil), infunc(t), 'Ut [V]') - Ucut[0],
                lambda t, ztil: self.zI2dvar(ztil2z(ztil), infunc(t), 'Ut [V]') - Ucut[1],
            ]
        else:
            evts = []
                
        if (zmap == 'logistic') and (intype == 'I'):
            evts.extend([
                lambda t, ztil: ztil[0] - z2ztil(ztol),
                lambda t, ztil: ztil[0] - z2ztil(1 - ztol),
                lambda t, ztil: ztil[1] - z2ztil(ztol),
                lambda t, ztil: ztil[1] - z2ztil(1 - ztol),
                lambda t, ztil: ztil[2] - z2ztil(ztol),
                lambda t, ztil: ztil[2] - z2ztil(1 - ztol),
                lambda t, ztil: ztil[3] - z2ztil(ztol),
                lambda t, ztil: ztil[3] - z2ztil(1 - ztol),
            ])
        
        for i, evt in enumerate(evts):
            evt.terminal = True
            evt.direction = -1 if i%2 == 0 else 1
        
        ztil0 = z2ztil(z0)
        if intype == 'I':
            if (((infunc(t[0]) > 0) and (evts[0](t[0], ztil0) <= 0))
                or ((infunc(t[0]) < 0) and (evts[1](t[0], ztil0) >= 0))):
                t = [t[0], t[0]]
        
        sol = spint.solve_ivp(
            rhstil, t, ztil0, events=evts,
            method='LSODA', vectorized=True,
            rtol=rtol, atol=atol, max_step=max_step,
        )
        sol.y = ztil2z(sol.y)
        sol.y_events = [ztil2z(y) for y in sol.y_events]
        
        sol.dvars = {}
        # sol.infunc = infunc
        sol.in_t = np.array([infunc(t) for t in sol.t])
        if intype == 'U':
            sol.It = U2I(sol.y, sol.in_t, sol.dvars)
        elif intype == 'I':
            sol.It = sol.in_t
        sol.Ucut = Ucut
        
        return sol
    
    def sol2dvar(self, sol, dv):
        if dv == 'all':
            sol.dvars = self.zI2dvar_all(sol.y, sol.It)
            return sol.dvars
        elif dv in sol.dvars:
            return sol.dvars[dv]
        else:
            return self.zI2dvar(sol.y, sol.It, dv, sol.dvars)
        
    def sol_stat(self, sol):
        sol.stat = {}
        
        hr = sol.t/3600
        sol.stat['Dis only [Ah]'] = spint.trapezoid(np.maximum(sol.It, 0), hr)
        sol.stat['Chg only [Ah]'] = spint.trapezoid(np.maximum(-sol.It, 0), hr)
        
        watt = sol.It*self.sol2dvar(sol, 'Ut [V]')
        sol.stat['Dis only [Wh]'] = spint.trapezoid(np.maximum(watt, 0), hr)
        sol.stat['Chg only [Wh]'] = spint.trapezoid(np.maximum(-watt, 0), hr)
        
        sol.stat['Brdg12 [mAh]'] = spint.trapezoid(self.sol2dvar(sol, 'Ie12 [A]'), hr)*1e3
        
        sol.stat['Ut avg [V]'] = self.sol2dvar(sol, 'Ut [V]').mean()
        sol.stat['I avg [A]'] = sol.It.mean()
        
        return sol.stat
        
    def plot_sol(self, sol, plot, xlabel='Time [h]', ax=None):
        if ax is None:
            fig, ax = plt.subplots(figsize=[4, 2.5])
        
        if xlabel == 'Time [h]':
            t = sol.t/3600
        elif xlabel == 'Time [min]':
            t = sol.t/60
        else:
            t = range(len(sol.t))
            
        lgcol = 1
        
        if plot == 'z':
            od = [0, 2, 1, 3]
            ln = ['r--', 'b--', 'r-', 'b-']
            for v, l in zip(od, ln):
                ax.plot(t, sol.y[v], l, label=self.state_vars[v])
            
            title = 'Electrode state of charge $z^\pm$'
            lgcol = 2
        elif plot == 'Li':
            ax.plot(t, self.sol2dvar(sol, 'Li1 [Ah]')*1e3, 'r-', label='Cell 1 Li')
            ax.plot(t, self.sol2dvar(sol, 'Li2 [Ah]')*1e3, 'b--', label='Cell 2 Li')
            
            title = 'Cell lithium content [mAh]'
        elif plot == 'I':
            var = ['-I1-', '-I2-', 'I1+', 'I2+']
            ln = ['r--', 'b--', 'r-', 'b-']
            for vs, l in zip(var, ln):
                sign, v = (-1, vs[1:]) if vs[0] == '-' else (1, vs)
                ax.plot(t, sign*self.sol2dvar(sol, v + ' [A]'), l, label=vs)
                
            title = 'Electrode current [A]'
            lgcol = 2
        elif plot == 'U-':
            var = ['U1-', 'U2-', 'Ut1-', 'Ut2-']
            ln = ['r-', 'b-', 'r--', 'b--']
            for v, l in zip(var, ln):
                ax.plot(t, self.sol2dvar(sol, v + ' [V]'), l, label=v)
            
            title = 'Anode OCV/terminal vol [V]'
            lgcol = 2
        elif plot == 'U+':
            var = ['U1+', 'U2+', 'Ut1+', 'Ut2+']
            ln = ['r-', 'b-', 'r--', 'b--']
            for v, l in zip(var, ln):
                ax.plot(t, self.sol2dvar(sol, v + ' [V]'), l, label=v)
                
            title = 'Cathode OCV/terminal vol [V]'
            lgcol = 2
        elif plot == 'Ut':
            ax.plot(t, self.sol2dvar(sol, 'U1ocv [V]'), 'r-', label='U1 ocv')
            ax.plot(t, self.sol2dvar(sol, 'U2ocv [V]'), 'b--', label='U2 ocv')
            ax.plot(t, self.sol2dvar(sol, 'Ut [V]'), 'g-.', label='Ut')
            
            title = 'Cell OCV/terminal vol [V]'
        elif plot == 'Ie':
            Ie = self.sol2dvar(sol, 'Ie12 [A]')
            ax.plot(t, Ie, label='Ie')
            title = 'Bridge 1->2 current [mA]'
        elif plot == 'dQe':
            Ie = self.sol2dvar(sol, 'Ie12 [A]')
            dqe = spint.cumulative_trapezoid(Ie*1e3, t, initial=0)
            ax.plot(t, dqe, label=f'Qe(1->2)={dqe[-1]:.2f}mAh')
            title = 'Bridge 1->2 charge count [mAh]'
        elif plot == 'Itot':
            ax.plot(t, sol.It, 'g-', label='I')
            title = 'Total current [A]'
        elif plot == 'Ichg':
            ax.plot(t, -sol.It, 'g-', label='-I')
            title = 'Total charge current [A]'
        elif plot == 'dQ':
            dq = spint.cumulative_trapezoid(sol.It, t, initial=0)
            ax.plot(t, dq, 'g-', label='Q=$\int I dt$')
            title = 'Discharge count [Ah]'
        elif plot == 'dQchg':
            dqc = spint.cumulative_trapezoid(-sol.It, t, initial=0)
            ax.plot(t, dqc, 'g-', label='Q=-$\int I dt$')
            title = 'Charge count [Ah]'
        elif plot == 'Q12max':
            q1, q2 = np.array([self.cellQmax(sol.Ucut, z)
                               for t, z in zip(sol.t, sol.y.T)]).T
            ax.plot(t, q1*1e3, 'r-', label='Q1')
            ax.plot(t, q2*1e3, 'b--', label='Q2')
            title = 'Total capacity [mAh]'
        elif plot == 'Qmax':
            q1, q2 = np.array([self.cellQmax(sol.Ucut, z)
                               for t, z in zip(sol.t, sol.y.T)]).T
            q = q1 + q2
            ax.plot(t, q, 'g', label='Q')
            title = 'Total capacity [Ah]'
        else:
            raise Exception('Invalid plotting option: ' + str(plot))
            
        set_ax(ax, xlabel=xlabel, title=title, legend=True, lgcol=lgcol, grid=True)
        
        return ax
    
    def plot_sol_all(self, sol, xlabel='Time [h]', chg=False):
        fig, axs = plt.subplots(5, 2, figsize=[10, 15], sharex='all')
        layout = np.array([
            ['Ichg', 'dQchg'] if chg else ['Itot', 'dQ'],
            ['z', 'I'],
            ['U-', 'U+'],
            ['Ut', 'Li'],
            ['Ie', 'dQe'],
        ])
        for i, (plot, ax) in enumerate(zip(layout.flatten(), axs.flatten())):
            self.plot_sol(sol, plot=plot, xlabel=xlabel, ax=ax)
            if i < 8:
                ax.set_xlabel('')
        return axs
    
    def plot_sol_inhomo(self, sol, xlabel='Time [h]'):
        fig, axs = plt.subplots(3, figsize=[12, 3], sharex='all')
        layout = ['Li', 'Q12max', 'Qmax']
        for plot, ax in zip(layout, axs):
            self.plot_sol(sol, plot=plot, xlabel=xlabel, ax=ax)
        return axs
    
    def plot_sols_inhomo(self, sim):
        if (not hasattr(sim, 'y')) or (len(sim.t) != len(sim.sols) + 1):
            sim.stack_sols(ends_only=True)
            sim.sol2dvar('all')
            sim.Ucut = sim.sols[0].Ucut
        
        fig, axs = plt.subplots(3, 2, figsize=[10, 8], sharex='all')
        
        h_step = sim.t[1:]/3600
        ind = sim.stat['I avg [A]'] >= 0
        axs[0, 0].plot(h_step[ind], sim.stat['Brdg12 [mAh]'][ind], 'o', label='dis steps')
        axs[0, 0].plot(h_step[~ind], sim.stat['Brdg12 [mAh]'][~ind], 's', label='chg steps')
        set_ax(axs[0, 0], title='Step brdg 1->2 [mAh]', legend=True, grid=True)
        
        mAh = np.cumsum(sim.stat['Brdg12 [mAh]'])
        axs[0, 1].plot(h_step, mAh, label=f'1->2 final={mAh[-1]:.2f}mAh')
        set_ax( axs[0, 1], title='Cumulative brdg 1->2 [mAh]', legend=True, grid=True)
        
        self.plot_sol(sim, plot='Li', ax=axs[1, 0])
        axs[1, 0].set_xlabel('')
        self.plot_sol(sim, plot='Q12max', ax=axs[2, 0])
        self.plot_sol(sim, plot='Qmax', ax=axs[2, 1])
        
        sim.plot_sols_count(i1=1, ax=axs[1, 1])
        axs[1, 1].set_xlabel('')
        
        
class OCP_R0:
    state_vars = [
        'z-',
        'z+',
    ]

    num_z = 2
    
    default_parameters = {
        'U- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'U_z01 [V]': None,
        'Qmax+ [Ah]': 1.0,
        'N/P': 1.1,
        'R0 [mOhm]': 50.,
        'z-ini': 0.9,
        'z+ini': 0.,
    }

    def U2I(self, y, U, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        return -(U - Uocv)/(p['R0 [mOhm]']/1e3)

    def P2I(self, y, P, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        r0 = p['R0 [mOhm]']/1e3
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        return (Uocv - np.sqrt(Uocv**2 - 4*r0*P))/(2*r0)

    def dydt(self, t, y, It=None, Ut=None, Pt=None, dvars=None):
        dvars = {} if dvars is None else dvars
        if Pt is not None:
            I = self.P2I(y, Pt(t), dvars)
        elif Ut is not None:
            I = self.U2I(y, Ut(t), dvars)
        else:
            I = It(t)
        p = self.parameters
        return np.array([
            -I/(p['N/P']*p['Qmax+ [Ah]']*3600),
            I/(p['Qmax+ [Ah]']*3600),
        ])

    def int_dydt(self, t, y0=None, *, I=None, U=None, P=None, Ucut=None, Icut=None):
        y0 = [self.parameters[(k + 'ini') if ' [' not in k else 'ini ['.join(k.split(' ['))]
              for k in self.state_vars] if y0 is None else y0
        y0 = np.array(y0).reshape(2, 1)

        assert (U is None) and (P is None)
        It = I if callable(I) or I is None else lambda t: I
        
        I = It(t)
        p = self.parameters
        y = np.vstack([
            spint.cumulative_trapezoid(-I, t, initial=0),
            spint.cumulative_trapezoid(I, t, initial=0),
        ])
        y = y0 + y / (np.array([p['N/P'], 1])*p['Qmax+ [Ah]']*3600).reshape(2, 1)

        sol = spint._ivp.ivp.OdeResult()
        sol.It, sol.dvars = It, {}
        
        otbd = ((y[0] < 0) | (y[0] > 1)
                | (y[1] < 0) | (y[1] > 1))
        if otbd.any():
            ind = otbd.nonzero()[0][0]
            sol.t, sol.y, sol.I = t[:ind], y[:, :ind], I[:ind]
        else:
            sol.t, sol.y, sol.I = t, y, I
        
        sol.U = self.sol2dvar(sol, 'Uterm [V]')
        return sol

    def scale_qmax(self, fac):
        p = self.parameters
        p['Qmax+ [Ah]'] *= fac
    
    der_vars = {
        'U- [V]': lambda p, y, I, v: p['U- [V]'](y[0]),
        'U+ [V]': lambda p, y, I, v: p['U+ [V]'](y[1]),
        'Uocv [V]': lambda p, y, I, v: v('U+ [V]') - v('U- [V]'),
        'Li- [Ah]': lambda p, y, I, v: y[0]*p['N/P']*p['Qmax+ [Ah]'],
        'Li+ [Ah]': lambda p, y, I, v: y[1]*p['Qmax+ [Ah]'],
        'Li [Ah]': lambda p, y, I, v: v('Li- [Ah]') + v('Li+ [Ah]'),
        'Li/P': lambda p, y, I, v: v('Li [Ah]')/p['Qmax+ [Ah]'],
        'Uterm [V]': lambda p, y, I, v: v('Uocv [V]') - I*(p['R0 [mOhm]']/1e3),
        'P-dch [W]': lambda p, y, I, v: I*v('Uterm [V]'),
        'P-irr [W]': lambda p, y, I, v: (I**2)*(p['R0 [mOhm]']/1e3),
        'P-rev [W]': lambda p, y, I, v: (
            -I*T0*(p['U+ [V]'].z2dudT(y[1]) - p['U- [V]'].z2dudT(y[0]))
        ),
        'P-heat [W]': lambda p, y, I, v: v('P-irr [W]') + v('P-rev [W]'),
    }
    
    def __init__(self, param={}):
        self.parameters = self.default_parameters.copy()
        self.set_param(param)
        
    def set_param(self, param):
        for k, v in param.items():
            assert k in self.parameters, f'No such parameter: {k}'
            self.parameters[k] = v

    def copy(self):
        return self.__class__(self.parameters)
                
    def yI2dvar(self, y, I, dv_name, dvars=None):
        dvars = {} if dvars is None else dvars
        if dv_name not in dvars:
            p = self.parameters
            v = lambda dv_name: self.yI2dvar(y, I, dv_name, dvars)
            dvars[dv_name] = self.der_vars[dv_name](p, y, I, v)
        return dvars[dv_name]
    
    def yI2dvar_all(self, y, I):
        dvars = {}
        return {k: self.yI2dvar(y, I, k, dvars) for k in self.der_vars}

    @property
    def li_inv(self):
        p = self.parameters
        return p['z-ini']*p['N/P']*p['Qmax+ [Ah]'] + p['z+ini']*p['Qmax+ [Ah]']

    @property
    def li2p(self):
        p = self.parameters
        return self.li_inv/p['Qmax+ [Ah]']

    @property
    def qmax_n(self):
        p = self.parameters
        return p['N/P']*p['Qmax+ [Ah]']

    @property
    def ocv(self):
        p = self.parameters
        return pyocv.OCV(
            p['U- [V]'], p['U+ [V]'], r_n2p=p['N/P'], zp0=self.li2p, u_z01=p['U_z01 [V]']
        )

    @property
    def zini(self):
        p = self.parameters
        return self.ocv.zn2z(p['z-ini'])

    @property
    def qmax(self):
        p = self.parameters
        return self.ocv.qmax_ucut(qmax_p=p['Qmax+ [Ah]'])
    
    def solve_ivp(self, t, y0=None, I=None, U=None, P=None, Ucut=None, Icut=None,
                  zmap='logistic', rtol=1e-4, atol=1e-4, max_step=np.inf):
        if zmap is None:
            z2ztil = lambda z: z
            ztil2z = lambda ztil: ztil
            dztil_dz = lambda z: 1
        elif zmap == 'logistic':
            # Use logistic transform to prevent z's from exitting [0, 1]
            z2ztil = logit
            ztil2z = logistic
            dztil_dz = lambda z: 1/(z*(1 - z))
        else:
            raise Exception(f'Invalid zmap option: {zmap}')

        y2ytil = lambda y: np.r_[z2ztil(y[:self.num_z]), y[self.num_z:]]
        ytil2y = lambda ytil: np.r_[ztil2z(ytil[:self.num_z]), ytil[self.num_z:]]
        
        y0 = [self.parameters[(k + 'ini') if ' [' not in k else 'ini ['.join(k.split(' ['))]
              for k in self.state_vars] if y0 is None else y0
        y0 = np.array(y0)

        ztol = 1e-8
        assert (I is not None) + (U is not None) + (P is not None) == 1
        It = I if callable(I) or I is None else lambda t: I
        Ut = U if callable(U) or U is None else lambda t: U
        Pt = P if callable(P) or P is None else lambda t: P
        def dytil_dt(t, ytil):
            ztil = ytil[:self.num_z]
            assert (
                (z2ztil(ztol/1e2) <= ztil).all() and (ztil <= z2ztil(1 - ztol/1e2)).all()
            ), f'Electrode SOC logit out of bound: {ztil}'
            z = ztil2z(ztil)
            y = np.r_[z, ytil[self.num_z:]]
            
            rhs = self.dydt(t, y, It=It, Ut=Ut, Pt=Pt)
            return np.r_[rhs[:self.num_z]*dztil_dz(z), rhs[self.num_z:]]

        if (I is not None) and (Ucut is not None):
            evts = [
                lambda t, ytil: self.yI2dvar(ytil2y(ytil), It(t), 'Uterm [V]') - Ucut[0],
                lambda t, ytil: self.yI2dvar(ytil2y(ytil), It(t), 'Uterm [V]') - Ucut[1],
            ]
        elif (P is not None) and (Ucut is not None):
            evts = [
                lambda t, ytil: self.yI2dvar(
                    ytil2y(ytil), self.P2I(ytil2y(ytil), Pt(t)), 'Uterm [V]'
                ) - Ucut[0],
                lambda t, ytil: self.yI2dvar(
                    ytil2y(ytil), self.P2I(ytil2y(ytil), Pt(t)), 'Uterm [V]'
                ) - Ucut[1],
            ]
        elif (U is not None) and (Icut is not None):
            evts = [
                lambda t, ytil: self.U2I(ytil2y(ytil), Ut(t)) - Icut,
                lambda t, ytil: self.U2I(ytil2y(ytil), Ut(t)) + Icut,
            ]
        else:
            evts = []       

        def z_under(i):
            return lambda t, ytil: ytil[i] - z2ztil(ztol)
        
        def z_over(i):
            return lambda t, ytil: ytil[i] - z2ztil(1 - ztol)
        
        for i in range(self.num_z):
            evts.extend([z_under(i), z_over(i)])
        
        for i, evt in enumerate(evts):
            evt.terminal = True
            evt.direction = -1 if i%2 == 0 else 1
            
        ytil0 = y2ytil(y0)
        if I is not None:
            if (((It(t[0]) > 0) and (evts[0](t[0], ytil0) <= 0))
                or ((It(t[0]) < 0) and (evts[1](t[0], ytil0) >= 0))):
                t = [t[0], t[0]]
        
        sol = spint.solve_ivp(
            dytil_dt, t, ytil0, events=evts,
            method='LSODA', rtol=rtol, atol=atol, max_step=max_step,
        )
        sol.y = ytil2y(sol.y)
        sol.y_events = [np.array([ytil2y(ytil) for ytil in ytils]) for ytils in sol.y_events]
        
        sol.dvars = {}
        if I is not None:
            sol.It = It
            sol.I = np.array([It(t) for t in sol.t])
            sol.U = self.sol2dvar(sol, 'Uterm [V]')
        elif U is not None:
            sol.Ut = Ut
            sol.U = np.array([Ut(t) for t in sol.t])
            sol.I = self.U2I(sol.y, sol.U, sol.dvars)
        else:
            sol.Pt = Pt
            sol.P = np.array([Pt(t) for t in sol.t])
            sol.I = self.P2I(sol.y, sol.P, sol.dvars)
            sol.U = self.sol2dvar(sol, 'Uterm [V]')
        
        return sol
    
    def sol2dvar(self, sol, dv_name):
        if dv_name == 'all':
            sol.dvars = self.yI2dvar_all(sol.y, sol.I)
            return sol.dvars
        elif dv_name in sol.dvars:
            return sol.dvars[dv_name]
        else:
            return self.yI2dvar(sol.y, sol.I, dv_name, sol.dvars)

    def sol_stat(self, sol):
        sol.stat = {}
        
        hr = sol.t/3600
        sol.stat['Dch only [Ah]'] = spint.trapezoid(np.maximum(sol.It, 0), hr)
        sol.stat['Chg only [Ah]'] = spint.trapezoid(np.maximum(-sol.It, 0), hr)
        
        watt = sol.I*self.sol2dvar(sol, 'Uterm [V]')
        sol.stat['Dch only [Wh]'] = spint.trapezoid(np.maximum(watt, 0), hr)
        sol.stat['Chg only [Wh]'] = spint.trapezoid(np.maximum(-watt, 0), hr)
        
        sol.stat['Uterm avg [V]'] = self.sol2dvar(sol, 'Uterm [V]').mean()
        sol.stat['I avg [A]'] = sol.I.mean()
        
        return sol.stat
    
    @ax_legend_grid
    def plot_zpn(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        ax.plot(t, sol.y[0]*100, 'r--', label=self.state_vars[0]
                + f': {sol.y[0, 0]*100:.1f}%->{sol.y[0, -1]*100:.1f}%')
        ax.plot(t, sol.y[1]*100, 'r:', label=self.state_vars[1]
                + f': {sol.y[1, 0]*100:.1f}%->{sol.y[1, -1]*100:.1f}%')
        set_ax(ax, xlabel=xlabel, title='Electrode state of charge [%]')
        return ax

    @ax_legend_grid
    def plot_z(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        z = self.ocv.zn2z(sol.y[0])
        ax.plot(t, z*100, 'r-', label=f'z: {z[0]*100:.1f}%->{z[-1]*100:.1f}%')
        set_ax(ax, xlabel=xlabel, title='Cell state of charge z [%]')
        return ax

    @ax_legend_grid
    def plot_lipn(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        ax.plot(t, self.sol2dvar(sol, 'Li- [Ah]'), 'g--', label='NE Li')
        ax.plot(t, self.sol2dvar(sol, 'Li+ [Ah]'), 'g:', label='PE Li')
        set_ax(ax, xlabel=xlabel, title='Electrode Li content [Ah]')
        return ax

    @ax_legend_grid
    def plot_li_inv(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        li = self.sol2dvar(sol, 'Li- [Ah]') + self.sol2dvar(sol, 'Li+ [Ah]')
        ax.plot(t, li, 'g-', label='QmaxLi')
        set_ax(ax, xlabel=xlabel, title='Lithium inventory [Ah]')
        return ax

    @ax_legend_grid
    def plot_Itot_dch(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        ax.plot(t, sol.I, 'k', label='I-dch')
        set_ax(ax, xlabel=xlabel, title='Total dch current [A]')
        return ax

    @ax_legend_grid
    def plot_Itot_chg(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        ax.plot(t, -sol.I, 'k', label='I-chg')
        set_ax(ax, xlabel=xlabel, title='Total chg current [A]')
        return ax

    @ax_legend_grid
    def plot_un(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        un = self.sol2dvar(sol, 'U- [V]')
        ax.plot(t, un, 'b--', label=f'U-: {un[0]:.2f}V->{un[-1]:.2f}V')
        set_ax(ax, xlabel=xlabel, title='NE/Anode OCV [V]')
        return ax

    @ax_legend_grid
    def plot_up(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        up = self.sol2dvar(sol, 'U+ [V]')
        ax.plot(t, up, 'b:', label=f'U+: {up[0]:.2f}V->{up[-1]:.2f}V')
        set_ax(ax, xlabel=xlabel, title='PE/Cathode OCV [V]')
        return ax

    @ax_legend_grid
    def plot_ucell(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        ocv = self.sol2dvar(sol, 'Uocv [V]')
        ax.plot(t, ocv, 'b-.', label=f'OCV: {ocv[0]:.2f}V->{ocv[-1]:.2f}V')
        ut = self.sol2dvar(sol, 'Uterm [V]')
        ax.plot(t, ut, 'b-', label=f'Term: {ut[0]:.2f}V->{ut[-1]:.2f}V')
        set_ax(ax, xlabel=xlabel, title='Cell OCV/terminal voltage [V]')
        return ax

    @ax_legend_grid
    def plot_upolar(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'Uterm [V]') - self.sol2dvar(sol, 'Uocv [V]')
        ax.plot(t, du*1e3, 'b', label=f'dU: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='Cell polarization voltage [mV]')
        return ax

    @ax_legend_grid
    def plot_dch_thrp(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        dq = spint.cumulative_trapezoid(sol.I, sol.t/3600, initial=0)
        ax.plot(t, dq, 'g', label=r'$Q_\mathrm{dch}=\int I_\mathrm{dch} \mathrm{d}t$'
                + f'={dq[-1]:.2g}Ah')
        set_ax(ax, xlabel=xlabel, title='Net dch throughput [Ah]')
        return ax

    @ax_legend_grid
    def plot_chg_thrp(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        dq = spint.cumulative_trapezoid(-sol.I, sol.t/3600, initial=0)
        ax.plot(t, dq, 'g', label=r'$Q_\mathrm{chg}=\int I_\mathrm{chg} \mathrm{d}t$'
                + f'={dq[-1]:.2g}Ah')
        set_ax(ax, xlabel=xlabel, title='Net chg throughput [Ah]')
        return ax

    @ax_legend_grid
    def plot_uterm_thrp(self, sol, *, sgn=None, fmt='b-', label='Uterm', ax=None):
        sgn = ('dch' if sol.I[0] >= 0 else 'chg') if sgn is None else sgn
        assert sgn in ('dch', 'chg'), f'Invalid option: sgn={sgn}'
        dq = spint.cumulative_trapezoid(sol.I if sgn == 'dch' else -sol.I, sol.t/3600, initial=0)
        ax.plot(dq, sol.U, fmt, label=label)
        set_ax(ax, xlabel=f'Net {sgn} throughput [Ah]', title='Terminal voltage [V]')
        return ax

    @ax_legend_grid
    def plot_power_out(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pw = sol.I * sol.U
        pw_mean = spint.trapezoid(pw, t)/t[-1]
        ax.plot(t, pw, 'k', label=f'Avg pow={pw_mean:.2g}W')
        set_ax(ax, xlabel=xlabel, title='Output power [W]')
        return ax

    @ax_legend_grid
    def plot_power_in(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pw = -sol.I * sol.U
        pw_mean = spint.trapezoid(pw, t)/t[-1]
        ax.plot(t, pw, 'k', label=f'Avg pow={pw_mean:.2g}W')
        set_ax(ax, xlabel=xlabel, title='Input power [W]')
        return ax

    @ax_legend_grid
    def plot_work_out(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pw = sol.I * sol.U
        w = spint.cumulative_trapezoid(pw, sol.t/3600, initial=0)
        ax.plot(t, w, 'g', label=f'Net total={w[-1]:.2g}Wh')
        set_ax(ax, xlabel=xlabel, title='Net output work [Wh]')
        return ax

    @ax_legend_grid
    def plot_work_in(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pw = -sol.I * sol.U
        w = spint.cumulative_trapezoid(pw, sol.t/3600, initial=0)
        ax.plot(t, w, 'g', label=f'Net total={w[-1]:.2g}Wh')
        set_ax(ax, xlabel=xlabel, title='Net input work [Wh]')
        return ax
        
    @ax_legend_grid
    def plot_heatpower(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pirr = self.sol2dvar(sol, 'P-irr [W]')
        pirr_mean = spint.trapezoid(pirr, t)/t[-1]
        prev = self.sol2dvar(sol, 'P-rev [W]')
        prev_mean = spint.trapezoid(prev, t)/t[-1]
        
        ax.plot(t, pirr, 'r-.', label=f'irr={pirr_mean:.2g}W')
        ax.plot(t, prev, 'g:', label=f'rev={prev_mean:.2g}W')
        ax.plot(t, pirr + prev, 'b-', label=f'tot={pirr_mean + prev_mean:.2g}W')
        set_ax(ax, xlabel=xlabel, title='Heat generation power [W]')
        return ax

    @ax_legend_grid
    def plot_heatwork(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        pirr = self.sol2dvar(sol, 'P-irr [W]')
        qirr = spint.cumulative_trapezoid(pirr, sol.t/3600, initial=0)
        prev = self.sol2dvar(sol, 'P-rev [W]')
        qrev = spint.cumulative_trapezoid(prev, sol.t/3600, initial=0)
        
        ax.plot(t, qirr, 'r-.', label=f'irr={qirr[-1]:.2g}Wh')
        ax.plot(t, qrev, 'g:', label=f'rev={qrev[-1]:.2g}Wh')
        ax.plot(t, qirr + qrev, 'b-', label=f'tot={qirr[-1] + qrev[-1]:.2g}Wh')
        set_ax(ax, xlabel=xlabel, title='Heat generation work [Wh]')
        return ax
    
    def plots_basic(self, sol, *, xlabel='Time [h]', sgn='dch'):
        fig, axs = plt.subplots(4, 2, figsize=[10, 11], sharex='col')

        assert sgn in {'dch', 'chg'}, f'Invalid sgn option: {sgn}'
        if sgn == 'dch':
            self.plot_Itot_dch(sol, xlabel=xlabel, ax=axs[0, 0])
            self.plot_dch_thrp(sol, xlabel=xlabel, ax=axs[1, 0])
        else:
            self.plot_Itot_chg(sol, xlabel=xlabel, ax=axs[0, 0])
            self.plot_chg_thrp(sol, xlabel=xlabel, ax=axs[1, 0])

        self.plot_ucell(sol, xlabel=xlabel, ax=axs[0, 1])
        self.plot_upolar(sol, xlabel=xlabel, ax=axs[1, 1])
        
        self.plot_zpn(sol, xlabel=xlabel, ax=axs[2, 0])
        if self.parameters['U_z01 [V]'] is not None:
            self.plot_z(sol, xlabel=xlabel, ax=axs[3, 0])
        else:
            self.plot_li_inv(sol, xlabel=xlabel, ax=axs[3, 0])

        self.plot_un(sol, xlabel=xlabel, ax=axs[2, 1])
        self.plot_up(sol, xlabel=xlabel, ax=axs[3, 1])

        [ax.set_xlabel(None) for ax in axs.flat[:6]]
        return axs

    def plots_upolar(self, sol, *, xlabel='Time [h]'):
        fig, axs = plt.subplots(1, 2, figsize=[10, 2.5])
        self.plot_ucell(sol, xlabel=xlabel, ax=axs[0])
        self.plot_upolar(sol, xlabel=xlabel, ax=axs[1])
        return axs

    def plots_power_work(self, sol, *, xlabel='Time [h]', sgn='dch'):
        fig, axs = plt.subplots(1, 2, figsize=[10, 2.5])
        assert sgn in {'dch', 'chg'}, f'Invalid sgn option: {sgn}'
        if sgn == 'dch':
            self.plot_power_out(sol, xlabel=xlabel, ax=axs[0])
            self.plot_work_out(sol, xlabel=xlabel, ax=axs[1])
        else:
            self.plot_power_in(sol, xlabel=xlabel, ax=axs[0])
            self.plot_work_in(sol, xlabel=xlabel, ax=axs[1])
        return axs
        
    def plots_heat(self, sol, *, xlabel='Time [h]'):
        fig, axs = plt.subplots(1, 2, figsize=[10, 2.5])
        self.plot_heatpower(sol, xlabel=xlabel, ax=axs[0])
        self.plot_heatwork(sol, xlabel=xlabel, ax=axs[1])
        return axs

    def sim_param_pert(self, name, vals, prot):
        sims = []
        for v in vals:
            model = self.copy()
            model.set_param({name: v})
            sim = Simulation(model)
            sim.run_prot(prot)
            sims.append(sim)
        return sims

    def plots_param_pert(self, name, vals, prot, sims=None):
        name, scale = (name[:-5], 'log') if name.endswith('[log]') else (name, 'linear')
        sims = self.sim_param_pert(name, vals, prot) if sims is None else sims

        fig, ax = plt.subplots(figsize=[10, 3])
        for sim, v in zip(sims, vals):
            sol = sim.stack_sols()
            ax.plot(sol.t/3.6e3, sol.U, label=f'{v:.3g}')

        set_ax(ax, xlabel='Time [h]', title=f'Terminal voltage [V] ({name} varied)',
               legend=True, grid=True)

        ns = len(sims[0].sols)
        fig, axs = plt.subplots(ns, 2, figsize=[10, 2.5*ns], sharex='col')
        for i in range(ns):
            ax = axs[i, 0]
            ahs = []
            for sim, v in zip(sims, vals):
                sol = sim.sols[i]
                ah = spint.cumulative_trapezoid(sol.I, sol.t/3600, initial=0)
                ax.plot(ah/ah[-1], sol.U, label=f'{v:.3g}')
                ahs.append(np.abs(ah[-1]))
            set_ax(ax, title=f'Step {i}', grid=True, legend=True)
            ax = axs[i, 1]
            ax.plot(vals, ahs, 'm-s')
            set_ax(ax, xscale=scale, grid=True)

        set_ax(axs[0, 0], title=axs[0, 0].get_title() + ': Terminal voltage [V]')
        set_ax(axs[0, 1], title='Chg/dch capacity [Ah]')
        set_ax(axs[-1, 0], xlabel='Normalized chg/dch throughput')
        set_ax(axs[-1, 1], xlabel=name)
        return sims

    def plots_param_pert_err(self, name, vals, data, prot=None, sims=None):
        name, scale = (name[:-5], 'log') if name.endswith('[log]') else (name, 'linear')
        prot = data.data2protocol() if prot is None else prot
        sims = self.sim_param_pert(name, vals, prot) if sims is None else sims

        uz, ah, ah2u = [], [], []
        for sim in sims:
            rmse_uz, err_ah, rmse_ah2u = data.rmse_steps_Uz_ah(sim.sols)
            uz.append(rmse_uz)
            ah.append(err_ah)
            ah2u.append(rmse_ah2u)
        uz, ah, ah2u = np.array(uz), np.array(ah), np.array(ah2u)

        for step in range(uz.shape[1]):
            fig, axs = plt.subplots(2, 2, figsize=[10, 5], sharex='col')

            ax = axs[0, 0]
            ax.plot(vals, ah[:, step]*1e3, 'g-s', label=f'Step {step + 1}')
            set_ax(ax, title='Q err [mAh]', legend=True, xscale=scale, grid=True)

            ax = axs[0, 1]
            ax.plot(vals, ah2u[:, step]*1e3, 'b-s')
            set_ax(ax, title='Q-to-U RMSE [mV]', xscale=scale, grid=True)

            ax = axs[1, 0]
            ax.plot(vals, uz[:, step]*1e3, 'b-s')
            set_ax(ax, xlabel=name, title='U shape RMSE [mV]', xscale=scale, grid=True)
            
            ax = axs[1, 1]
            ax.plot(vals, np.sqrt(uz[:, step]**2 + ah2u[:, step]**2)*1e3, 'b-s')
            set_ax(ax, xlabel=name, title='Total U RMSE [mV]', xscale=scale, grid=True)
        return axs

    @staticmethod
    def dp_qmax(sim, data):
        ah_exp = [data.df.loc[(cyc, step), 'Ah'].iloc[-1]
                  for (cyc, step) in data.df.index.unique()]
        ah_sim = [np.abs(spint.trapezoid(sol.I, sol.t/3600)) for sol in sim.sols]
        ah_exp, ah_sim = np.array(ah_exp), np.array(ah_sim)
        qmax_fac = (ah_sim*ah_exp).sum()/(ah_sim**2).sum()
        
        sim.model.scale_qmax(qmax_fac)
        for sol in sim.sols:
            sol.t *= qmax_fac

    @staticmethod
    def dp_r0(sim, data):
        Itot = np.hstack([sol.I for sol in sim.sols])
        U = np.hstack([sol.U for sol in sim.sols])
        
        U_data = []
        for i, (cyc, step) in enumerate(data.df.index.unique()):
            u_step = data.df.loc[(cyc, step), 'Volt']
            t_step = data.df.loc[(cyc, step), 'StepTime'].apply(lambda td: td.total_seconds())
            t = sim.sols[i].t - sim.sols[i].t[0]
            U_data.append(spintp.interp1d(t_step, u_step, fill_value='extrapolate')(t))    
        U_data = np.hstack(U_data)
        
        dr0 = np.linalg.lstsq(np.c_[-Itot], U_data - U, rcond=None)[0]
        p = sim.model.parameters
        p['R0 [mOhm]'] += dr0*1e3
            
    def param_est(self, param, data, prot=None, solve='ode', glb=False, update=False,
                  dp_pre=lambda p: None, dp_post=lambda sim, data: None):
        if prot is None:
            prot = data.data2protocol()
            
        p_names, p_bounds, pmod2p, p2pmod = [], [], [], []
        iden = lambda x: x
        for name, bound, *ptran in param:
            if name.endswith('[log]'):
                p_names.append(name[:-len('[log]')])
                pmod2p.append(np.log)
                p2pmod.append(np.exp)
                p_bounds.append(tuple(map(pmod2p[-1], bound)))
            elif len(ptran) > 0:
                p_names.append(name)
                pmod2p.append(p_tran[0])
                p2pmod.append(p_tran[1])
                p_bounds.append(tuple(map(pmod2p[-1], bound)))
            else:
                p_names.append(name)
                pmod2p.append(iden)
                p2pmod.append(iden)
                p_bounds.append(bound)
        
        p0 = [f(self.parameters[k]) for k, f in zip(p_names, pmod2p)]
        
        def p2sim(p):
            model = self.copy()
            model.set_param({k: f(v) for k, v, f in zip(p_names, p, p2pmod)})
            dp_pre(model.parameters)
            sim = Simulation(model)
            try:
                sim.run_prot(prot, solve=solve)
            except Exception as ex:
                raise ObjectiveError(f'p={p}: ' + repr(ex), p=p,
                                     obj_info={'sim': sim, 'prot': prot})
            return sim

        def p2err(p):
            sim = p2sim(p)
            for sol in sim.sols:
                if np.isnan(sol.y).any() or (sol.t[-1] - sol.t[0] < 1):
                    return np.inf
            
            # ah_exp = [data.df.loc[(cyc, step), 'Ah'].iloc[-1]
            #           for (cyc, step) in data.df.index.unique()]
            # ah_sim = [np.abs(spint.trapezoid(sol.I, sol.t/3600)) for sol in sim.sols]
            # ah_exp, ah_sim = np.array(ah_exp), np.array(ah_sim)
            # qmax_fac = (ah_sim*ah_exp).sum()/(ah_sim**2).sum()
            
            # sim.model.scale_qmax(qmax_fac)
            # for sol in sim.sols:
            #     sol.t *= qmax_fac

            dp_post(sim, data)
            p2err.info = {'p': sim.model.parameters}
            
            rmse_uz, _, rmse_ah2u = data.rmse_steps_Uz_ah(sim.sols)
            return (rmse_uz**2 + rmse_ah2u**2).mean()

        def npv2str(n, p, v, info=None):
            rmse = np.sqrt(v)*1e3
            p_str = (f'#{n}, rmse={rmse:.1f}mV: '
                     + ', '.join(f'{f(x):.4g}' for x, f in zip(p, p2pmod)))
            p2_str = ', '.join(f'{k}={v:.4g}' for k, v in info['p'].items()
                               if isinstance(v, (float, int)))
            return p_str + ' || ' + p2_str + '\n'

        obj = Objective(p2err, npv2str)

        if glb:
            res = spopt.differential_evolution(
                obj, bounds=p_bounds, x0=p0,
                maxiter=100, polish=False,
            )
        else:
            res = spopt.minimize(
                obj, p0, bounds=p_bounds,
                # tol=1e-8, jac='2-point', options={'finite_diff_rel_step': 1e-2}
            )

        if update:
            self.set_param(obj.opt[-1]['info']['p'])

        return {'opt_res': res, 'obj': obj}
    

class OCP_R0RC(OCP_R0):
    state_vars = [
        'z-',
        'z+',
        'I_R1 [A]',
    ]

    num_z = 2
    
    default_parameters = {
        'U- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'U_z01 [V]': None,
        'Qmax+ [Ah]': 1.0,
        'N/P': 1.1,
        'R0 [mOhm]': 50.,
        'R1 [mOhm]': 50.,
        'tau1 [s]': 200.,
        'z-ini': 0.9,
        'z+ini': 0.,
        'I_R1ini [A]': 0.,
    }

    def U2I(self, y, U, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        return -(U - Uocv - Urc1)/(p['R0 [mOhm]']/1e3)

    def P2I(self, y, P, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        r0 = p['R0 [mOhm]']/1e3
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        Ufix = Uocv + Urc1
        return (Ufix - np.sqrt(Ufix**2 - 4*r0*P))/(2*r0)

    def dydt(self, t, y, It=None, Ut=None, Pt=None, dvars=None):
        dvars = {} if dvars is None else dvars
        if Pt is not None:
            I = self.P2I(y, Pt(t), dvars)
        elif Ut is not None:
            I = self.U2I(y, Ut(t), dvars)
        else:
            I = It(t)
        p = self.parameters
        return np.array([
            -I/(p['N/P']*p['Qmax+ [Ah]']*3600),
            I/(p['Qmax+ [Ah]']*3600),
            (I - y[2])/p['tau1 [s]'],
        ])

    def int_dydt(self, t, y0=None, *, I=None, U=None, P=None, Ucut=None, Icut=None):
        y0 = [self.parameters[(k + 'ini') if ' [' not in k else 'ini ['.join(k.split(' ['))]
              for k in self.state_vars] if y0 is None else y0
        y0 = np.array(y0).reshape(3, 1)

        assert (U is None) and (P is None)
        It = I if callable(I) or I is None else lambda t: I
        
        I = It(t)
        p = self.parameters
        y = np.vstack([
            spint.cumulative_trapezoid(-I, t, initial=0),
            spint.cumulative_trapezoid(I, t, initial=0),
        ])
        y = y0[:2] + y/(np.array([p['N/P'], 1])*p['Qmax+ [Ah]']*3600).reshape(2, 1)

        sol = spint._ivp.ivp.OdeResult()
        sol.It, sol.dvars = It, {}
        
        otbd = ((y[0] < p['U- [V]'].zmin) | (y[0] > p['U- [V]'].zmax)
                | (y[1] < p['U+ [V]'].zmin) | (y[1] > p['U+ [V]'].zmax))
        if otbd.any():
            ind = otbd.nonzero()[0][0]
            sol.t, sol.y, sol.I = t[:ind], y[:, :ind], I[:ind]
        else:
            sol.t, sol.y, sol.I = t, y, I

        sol.y = np.vstack([
            sol.y,
            solve_lin_ode_concoeff_sca(1/p['tau1 [s]'], I/p['tau1 [s]'], sol.t, y0[2])
        ])
        sol.U = self.sol2dvar(sol, 'Uterm [V]')
        return sol

    def scale_qmax(self, fac):
        p = self.parameters
        p['Qmax+ [Ah]'] *= fac
        p['tau1 [s]'] *= fac
    
    der_vars = {
        'U- [V]': lambda p, y, I, v: p['U- [V]'](y[0]),
        'U+ [V]': lambda p, y, I, v: p['U+ [V]'](y[1]),
        'Uocv [V]': lambda p, y, I, v: v('U+ [V]') - v('U- [V]'),
        'Li- [Ah]': lambda p, y, I, v: y[0]*p['N/P']*p['Qmax+ [Ah]'],
        'Li+ [Ah]': lambda p, y, I, v: y[1]*p['Qmax+ [Ah]'],
        'Li [Ah]': lambda p, y, I, v: v('Li- [Ah]') + v('Li+ [Ah]'),
        'Li/P': lambda p, y, I, v: v('Li [Ah]')/p['Qmax+ [Ah]'],
        'dU-R0 [V]': lambda p, y, I, v: -I*(p['R0 [mOhm]']/1e3),
        'dU-RC1 [V]': lambda p, y, I, v: -y[2]*(p['R1 [mOhm]']/1e3),
        'Uterm [V]': lambda p, y, I, v: v('Uocv [V]') + v('dU-R0 [V]') + v('dU-RC1 [V]'),
        'P-dch [W]': lambda p, y, I, v: I*v('Uterm [V]'),
        'P-irr [W]': lambda p, y, I, v: (
            (I**2)*(p['R0 [mOhm]']/1e3) + (y[2]**2)*(p['R1 [mOhm]']/1e3)
        ),
        'P-rev [W]': lambda p, y, I, v: (
            -I*T0*(p['U+ [V]'].z2dudT(y[1]) - p['U- [V]'].z2dudT(y[0]))
        ),
        'P-heat [W]': lambda p, y, I, v: v('P-irr [W]') + v('P-rev [W]'),
    }

    @ax_legend_grid
    def plot_du_r0(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'dU-R0 [V]')
        ax.plot(t, du*1e3, 'b', label=r'dU_R0'
                + f': {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='R0 polarization voltage [mV]')
        return ax

    @ax_legend_grid
    def plot_du_rc1(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'dU-RC1 [V]')
        ax.plot(t, du*1e3, 'b', label=r'dU_RC1'
                + f': {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='RC1 polarization voltage [mV]')
        return ax

    def plots_upolar(self, sol, *, xlabel='Time [h]'):
        fig, axs = plt.subplots(2, 2, figsize=[10, 5.5], sharex='col')
        self.plot_ucell(sol, xlabel=xlabel, ax=axs[0, 0])
        self.plot_upolar(sol, xlabel=xlabel, ax=axs[0, 1])
        self.plot_du_r0(sol, xlabel=xlabel, ax=axs[1, 0])
        self.plot_du_rc1(sol, xlabel=xlabel, ax=axs[1, 1])
        axs[0, 0].set_xlabel(None)
        axs[0, 1].set_xlabel(None)
        return axs

    @classmethod
    def dp_r0r1(cls, sim, data):
        Itot = np.hstack([sol.I for sol in sim.sols])
        I1 = np.hstack([sol.y[cls.num_z] for sol in sim.sols])
        U = np.hstack([sol.U for sol in sim.sols])
        
        U_data = []
        for i, (cyc, step) in enumerate(data.df.index.unique()):
            u_step = data.df.loc[(cyc, step), 'Volt']
            t_step = data.df.loc[(cyc, step), 'StepTime'].apply(lambda td: td.total_seconds())
            t = sim.sols[i].t - sim.sols[i].t[0]
            U_data.append(spintp.interp1d(t_step, u_step, fill_value='extrapolate')(t))    
        U_data = np.hstack(U_data)
        
        dr0, dr1 = np.linalg.lstsq(np.c_[-Itot, -I1], U_data - U, rcond=None)[0]
        p = sim.model.parameters
        p['R0 [mOhm]'] += dr0*1e3
        p['R1 [mOhm]'] += dr1*1e3


def Make_ECM_V(ECM):
    class ECM_V(ECM):
        def solve_ivp(self, t, y0=None, I=None, U=None, P=None, Ucut=None, Icut=None,
                      zmap='logistic', rtol=1e-4, atol=1e-4, **kwargs):
            if zmap is None:
                z2ztil = lambda z: z
                ztil2z = lambda ztil: ztil
                dztil_dz = lambda z: 1
            elif zmap == 'logistic':
                # Use logistic transform to prevent z's from exitting [0, 1]
                z2ztil = logit
                ztil2z = logistic
                dztil_dz = lambda z: 1/(z*(1 - z))
            else:
                raise Exception(f'Invalid zmap option: {zmap}')
    
            y2ytil = lambda y: np.r_[z2ztil(y[:self.num_z]), y[self.num_z:]]
            ytil2y = lambda ytil: np.r_[ztil2z(ytil[:self.num_z]), ytil[self.num_z:]]
            
            y0 = [self.parameters[(k + 'ini') if ' [' not in k else 'ini ['.join(k.split(' ['))]
                  for k in self.state_vars] if y0 is None else y0
            y0 = np.array(y0)
    
            ztol = 1e-8
            assert (I is not None) + (U is not None) + (P is not None) == 1
            It = I if callable(I) or I is None else lambda t: I
            Ut = U if callable(U) or U is None else lambda t: U
            Pt = P if callable(P) or P is None else lambda t: P
            def dytil_dt(t, ytil):
                ztil = ytil[:self.num_z]
                assert (
                    (z2ztil(ztol/1e2) <= ztil).all() and (ztil <= z2ztil(1 - ztol/1e2)).all()
                ), f'Electrode SOC logit out of bound: {ztil}'
                z = ztil2z(ztil)
                y = np.r_[z, ytil[self.num_z:]]
                
                rhs = self.dydt(t, y, It=It, Ut=Ut, Pt=Pt)
                return np.r_[rhs[:self.num_z]*dztil_dz(z), rhs[self.num_z:]]
    
            self._It = []
            ytil0 = y2ytil(y0)
            sol = spint.solve_ivp(
                dytil_dt, t, ytil0, method='LSODA', rtol=rtol, atol=atol, **kwargs
            )
            sol.y = ytil2y(sol.y)
            
            self._It = np.array(self._It)
            sol.I = spintp.interp1d(
                self._It[:, 0], self._It[:, 1], kind='linear', fill_value='extrapolate'
            )(sol.t)
            
            sol.dvars = {}
            sol.U = self.sol2dvar(sol, 'Uterm [V]')
            
            if I is not None:
                sol.It = It
            elif U is not None:
                sol.Ut = Ut
            else:
                sol.Pt = Pt
    
            return sol

    return ECM_V
    

@Make_ECM_V
class OCP_R0RC_V(OCP_R0RC):
    def dydt(self, t, y, It=None, Ut=None, Pt=None, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Imin = self.U2I(y, p['U_z01 [V]'][1], dvars) # Max chg current
        Imax = self.U2I(y, p['U_z01 [V]'][0], dvars) # Nax dch current
        
        if Pt is not None:
            if self.yI2dvar(y, Imax, 'P-dch [W]') <= Pt(t):
                I = Imax
            elif self.yI2dvar(y, Imin, 'P-dch [W]') >= Pt(t):
                I = Imin
            else:
                I = self.P2I(y, Pt(t), dvars)
        elif Ut is not None:
            I = self.U2I(y, Ut(t), dvars)
        else:
            I = It(t)
        
        I = min(I, Imax)
        I = max(I, Imin)
        self._It.append((t, I))
        
        return np.array([
            -I/(p['N/P']*p['Qmax+ [Ah]']*3600),
            I/(p['Qmax+ [Ah]']*3600),
            (I - y[2])/p['tau1 [s]'],
        ])
        

class ButlerVolmer:
    def __init__(self, Crate0, E=0, alpha=0.5):
        self.Crate0 = Crate0
        self.E = E
        self.alpha = alpha

    def __call__(self, eta, x, T=T0):
        return (
            self.Crate0*np.exp(self.E/R*(1/T0 - 1/T))
            *(x**self.alpha * (1 - x)**(1 - self.alpha))
            *(self.ano_exp(eta, T) - self.cat_exp(eta, T))
        )

    def ano_exp(self, eta, T=T0):
        return np.exp((1 - self.alpha)*(F/(R*T))*eta)

    def cat_exp(self, eta, T=T0):
        return np.exp(-self.alpha*(F/(R*T))*eta)

    def d_eta(self, eta, x, T=T0):
        Uk = R*T/F
        return (
            self.Crate0*np.exp(self.E/R*(1/T0 - 1/T))
            *(x**self.alpha * (1 - x)**(1 - self.alpha))
            *((1 - self.alpha)/Uk*self.ano_exp(eta, T) + self.alpha/Uk*self.cat_exp(eta, T))
        )

    def d_eta2(self, eta, x, T=T0):
        Uk = R*T/F
        return (
            self.Crate0*np.exp(self.E/R*(1/T0 - 1/T))
            *(x**self.alpha * (1 - x)**(1 - self.alpha))
            *(((1 - self.alpha)/Uk)**2*self.ano_exp(eta, T)
             - (self.alpha/Uk)**2*self.cat_exp(eta, T))
        )

    def inv_nr(self, Crate, x, T=T0, tol=1e-8, maxite=30):
        eta0 = np.inf
        eta = 5*np.where(np.array(Crate) >= 0, R*T/F/(1-self.alpha), -R*T/F/self.alpha)
        # eta = 0
        C_eta = self(eta, x, T)
        count = 0
        while ((count <= maxite)
               and (np.any(np.abs(C_eta - Crate) > tol)
                    or np.any(np.abs(eta - eta0) > tol))):
            count += 1
            eta0, C_eta0 = eta, C_eta
            eta = eta0 - (C_eta0 - Crate)/self.d_eta(eta0, x, T) # Newton-Raphson
            C_eta = self(eta, x, T)
        
        assert count <= maxite, (eta, Crate, x, (self.Crate0, self.alpha))
        return eta

    def inv_bisec(self, Crate, x, T=T0, tol=1e-3):
        Crate, x, T = np.array(Crate), np.array(x), np.array(T)
        etal = np.where(Crate >= 0, 0, -2)
        etar = np.where(Crate >= 0, 2, 0)
        C_etal = self(etal, x, T)
        C_etar = self(etar, x, T)
        assert np.all((Crate - C_etal)*(Crate - C_etar) <= 0), (Crate, x, T)
        count = 0
        while np.any(etar - etal > tol):
            count += 1
            etam = 0.5*(etal + etar)
            C_etam = self(etam, x, T)
            etal = np.where(C_etam >= Crate, etal, etam)
            etar = np.where(C_etam >= Crate, etam, etar)
        return 0.5*(etal + etar)

    inv = inv_nr

    @ax53_legend_grid
    def plot_bv_alpha(self, x=0.5, alphas=np.arange(0.1, 0.91, 0.2), *, ax=None):
        c = np.arange(-5, 5.01, 0.05)
        for alpha in alphas:
            bv = pyecm.ButlerVolmer(self.Crate0, alpha=alpha)
            etas = bv.inv(c, x)
            ax.plot(etas*1e3, c, label=f'{alpha:.2f}')
            
            a = (1 - alpha)/alpha
            eta_inf = -2*np.log(a)/(a + 1)*u_thm/alpha # inflection
            ax.plot(eta_inf*1e3, bv(eta_inf, x), 'ko')
        
        set_ax(ax, xlabel='Electrode overpotential [mV]', ylabel='Anodic C-rate [h-1]',
               title=f'Butler-Volmer (x={x:.2f}, alpha varied)')
        return ax
    
    @ax53_legend_grid
    def plot_bv_x(self, alpha=0.5, xs=np.arange(0.1, 0.91, 0.2), *, ax=None):
        c = np.arange(-5, 5.01, 0.05)
        for x in xs:
            bv = pyecm.ButlerVolmer(self.Crate0, alpha=alpha)
            etas = bv.inv(c, x)
            ax.plot(etas*1e3, c, label=f'{x:.2f}')
            
            a = (1 - alpha)/alpha
            eta_inf = -2*np.log(a)/(a + 1)*u_thm/alpha # inflection
            ax.plot(eta_inf*1e3, bv(eta_inf, x), 'ko')
        
        set_ax(ax, xlabel='Electrode overpotential [mV]', ylabel='Anodic C-rate [h-1]',
               title=f'Butler-Volmer (alpha={alpha:.2f}, x varied)')
        return ax

    @ax53_legend_grid
    def plot_r_alpha(self, x=0.5, alphas=np.arange(0.1, 0.91, 0.2), *, ax=None):
        c = np.arange(-4.975, 4.976, 0.05)
        for alpha in alphas:
            bv = pyecm.ButlerVolmer(self.Crate0, alpha=alpha)
            etas = bv.inv(c, x)
            ax.plot(c, etas/c*1e3, label=f'{alpha:.2f}')
        
        set_ax(ax, ylabel='Eqv BV resistance [mOhm]', xlabel='Anodic C-rate [h-1]',
               title=f'x={x:.2f}, exch=1A, alpha varied')
        return ax
    
    @ax53_legend_grid
    def plot_r_x(self, alpha=0.5, xs=np.arange(0.1, 0.91, 0.2), *, ax=None):
        c = np.arange(-4.975, 4.976, 0.05)
        for x in xs:
            bv = pyecm.ButlerVolmer(self.Crate0, alpha=alpha)
            etas = bv.inv(c, x)
            ax.plot(c, etas/c*1e3, label=f'{x:.2f}')
        
        set_ax(ax, ylabel='Eqv BV resistance [mOhm]', xlabel='Anodic C-rate [h-1]',
               title=f'alpha={alpha:.2f}, exch=1A, alpha varied')
        return ax


class OCP_R0RC_BV(OCP_R0RC):
    default_parameters = {
        'U- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'U_z01 [V]': None,
        'Qmax+ [Ah]': 1.,
        'N/P': 1.1,
        'R0 [mOhm]': 50.,
        'R1 [mOhm]': 50.,
        'tau1 [s]': 200.,
        'Crate0- [h-1]': 3.,
        'E- [kJ.mol-1]': 0.,
        'alpha-': 0.5,
        'Crate0+ [h-1]': 3.,
        'E+ [kJ.mol-1]': 0.,
        'alpha+': 0.5,
        'z-ini': 0.9,
        'z+ini': 0.,
        'I_R1ini [A]': 0.,
    }

    def U2I(self, y, U, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        return self.bv_U2I(y[0], y[1], U - Uocv - Urc1)

    def P2I(self, y, P, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        Ufix = Uocv + Urc1
        return self.bv_P2I(y[0], y[1], Ufix, P)

    def scale_qmax(self, fac):
        p = self.parameters
        p['Qmax+ [Ah]'] *= fac
        p['tau1 [s]'] *= fac
        p['Crate0- [h-1]'] /= fac
        p['Crate0+ [h-1]'] /= fac
    
    der_vars = {
        'U- [V]': lambda p, y, I, v: p['U- [V]'](y[0]),
        'U+ [V]': lambda p, y, I, v: p['U+ [V]'](y[1]),
        'Uocv [V]': lambda p, y, I, v: v('U+ [V]') - v('U- [V]'),
        'Li- [Ah]': lambda p, y, I, v: y[0]*p['N/P']*p['Qmax+ [Ah]'],
        'Li+ [Ah]': lambda p, y, I, v: y[1]*p['Qmax+ [Ah]'],
        'Li [Ah]': lambda p, y, I, v: v('Li- [Ah]') + v('Li+ [Ah]'),
        'Li/P': lambda p, y, I, v: v('Li [Ah]')/p['Qmax+ [Ah]'],
        'dU-R0 [V]': lambda p, y, I, v: -I*(p['R0 [mOhm]']/1e3),
        'dU-RC1 [V]': lambda p, y, I, v: -y[2]*(p['R1 [mOhm]']/1e3),
        'eta- [V]': lambda p, y, I, v: ButlerVolmer(
            p['Crate0- [h-1]'], p['E- [kJ.mol-1]']*1e3, p['alpha-']
        ).inv(I/(p['N/P']*p['Qmax+ [Ah]']), p['U- [V]'].z2x(y[0])),
        'eta+ [V]': lambda p, y, I, v: ButlerVolmer(
            p['Crate0+ [h-1]'], p['E+ [kJ.mol-1]']*1e3, p['alpha+']
        ).inv(-I/p['Qmax+ [Ah]'], p['U+ [V]'].z2x(y[1])),
        'Uterm [V]': lambda p, y, I, v: (
            v('Uocv [V]') + v('dU-R0 [V]') + v('dU-RC1 [V]') - v('eta- [V]') + v('eta+ [V]')
        ),
        'P-dch [W]': lambda p, y, I, v: I*v('Uterm [V]'),
        'P-irr [W]': lambda p, y, I, v: (
            (I**2)*(p['R0 [mOhm]']/1e3) + (y[2]**2)*(p['R1 [mOhm]']/1e3)
            + I*(v('eta- [V]') - v('eta+ [V]'))
        ),
        'P-rev [W]': lambda p, y, I, v: (
            -I*T0*(p['U+ [V]'].z2dudT(y[1]) - p['U- [V]'].z2dudT(y[0]))
        ),
        'P-heat [W]': lambda p, y, I, v: v('P-irr [W]') + v('P-rev [W]'),
    }

    def bv_U2I_nr(self, zn, zp, U_bvr0, T=T0, tol=1e-8, maxite=30):
        p = self.parameters
        bvn, bvp = self.bv_n, self.bv_p
        xn, xp = p['U- [V]'].z2x(zn), p['U+ [V]'].z2x(zp)
        qmaxn, qmaxp, r0 = p['N/P']*p['Qmax+ [Ah]'], p['Qmax+ [Ah]'], p['R0 [mOhm]']/1e3
        
        I, U_I, eta_n, eta_p = 0, 0, 0, 0
        I0 = np.inf
        count = 0
        while (count <= maxite) and ((np.abs(I - I0) > tol) or (np.abs(U_I - U_bvr0) > tol)):
            count += 1
            I0, U_I0, eta_n0, eta_p0 = I, U_I, eta_n, eta_p
            dUdI = -r0 - 1/qmaxn/bvn.d_eta(eta_n0, xn, T) - 1/qmaxp/bvp.d_eta(eta_p0, xp, T)
            I = I0 - (U_I0 - U_bvr0)/dUdI
            eta_n, eta_p = bvn.inv(I/qmaxn, xn, T), bvp.inv(-I/qmaxp, xp, T)
            U_I = eta_p - eta_n - I*r0

        assert count <= maxite, (zn, zp, U_bvr0)
        return I

    def bv_P2I_nr(self, zn, zp, Ufix, P, T=T0, tol=1e-8, maxite=30):
        p = self.parameters
        bvn, bvp = self.bv_n, self.bv_p
        xn, xp = p['U- [V]'].z2x(zn), p['U+ [V]'].z2x(zp)
        qmaxn, qmaxp, r0 = p['N/P']*p['Qmax+ [Ah]'], p['Qmax+ [Ah]'], p['R0 [mOhm]']/1e3
        
        I, P_I, eta_n, eta_p = 0, 0, 0, 0
        I0 = np.inf
        count = 0
        while (count <= maxite) and (
            np.any(np.abs(I - I0) > tol) or np.any(np.abs(P_I - P) > tol)
        ):
            count += 1
            I0, P_I0, eta_n0, eta_p0 = I, P_I, eta_n, eta_p
            dPdI = Ufix - 2*r0*I0 + eta_p0 - eta_n0 + I0*(
                -1/qmaxn/bvn.d_eta(eta_n0, xn, T) - 1/qmaxp/bvp.d_eta(eta_p0, xp, T)
            )
            I = I0 - (P_I0 - P)/dPdI
            eta_n, eta_p = bvn.inv(I/qmaxn, xn, T), bvp.inv(-I/qmaxp, xp, T)
            P_I = I*(Ufix + eta_p - eta_n - I*r0)

        assert count <= maxite, (zn, zp, Ufix, P)
        return I

    def bv_U2I_bisec(self, zn, zp, U_bvr0, T=T0, tol=1e-3):
        p = self.parameters
        bvn, bvp = self.bv_n, self.bv_p
        xn, xp = p['U- [V]'].z2x(zn), p['U+ [V]'].z2x(zp)
        qmaxn, qmaxp, r0 = p['N/P']*p['Qmax+ [Ah]'], p['Qmax+ [Ah]'], p['R0 [mOhm]']/1e3

        zn, zp, U_bvr0, T = np.array(zn), np.array(zp), np.array(U_bvr0), np.array(T)
        Ibvn = bvn(-U_bvr0, xn, T)*qmaxn
        Ibvp = -bvp(U_bvr0, xp, T)*qmaxp
        Il = np.where(U_bvr0 < 0, -1e-8*qmaxp, np.maximum(-U_bvr0/r0, np.maximum(Ibvn, Ibvp)))
        Ir = np.where(U_bvr0 < 0, np.minimum(-U_bvr0/r0, np.minimum(Ibvn, Ibvp)), 1e-8*qmaxp)
        eta_nl, eta_pl = bvn.inv(Il/qmaxn, xn, T), bvp.inv(-Il/qmaxp, xp, T)
        eta_nr, eta_pr = bvn.inv(Ir/qmaxn, xn, T), bvp.inv(-Ir/qmaxp, xp, T)
        U_Il = eta_pl - eta_nl - Il*r0
        U_Ir = eta_pr - eta_nr - Ir*r0

        assert np.all((U_Il - U_bvr0)*(U_Ir - U_bvr0) <= 0), (
            zn, zp, U_bvr0, (Il, U_Il), (Ir, U_Ir)
        )

        I_scale = np.maximum(np.abs(Il), np.abs(Ir)).max()
        count = 0
        while np.any(Ir - Il > max(tol, tol*I_scale)):
            count += 1
            Im = 0.5*(Il + Ir)
            eta_nm, eta_pm = bvn.inv(Im/qmaxn, xn, T), bvp.inv(-Im/qmaxp, xp, T)
            U_Im = eta_pm - eta_nm - Im*r0
            
            i = (U_Il - U_bvr0)*(U_Im - U_bvr0) <= 0
            Ir = np.where(i, Im, Ir)
            U_Ir = np.where(i, U_Im, U_Ir)
            Il = np.where(i, Il, Im)
            U_Il = np.where(i, U_Il, U_Im)
        
        return 0.5*(Il + Ir)

    def bv_U2I_bisec_scalar(self, zn, zp, U_bvr0, T=T0, tol=1e-3):
        p = self.parameters
        bvn, bvp = self.bv_n, self.bv_p
        xn, xp = p['U- [V]'].z2x(zn), p['U+ [V]'].z2x(zp)
        qmaxn, qmaxp, r0 = p['N/P']*p['Qmax+ [Ah]'], p['Qmax+ [Ah]'], p['R0 [mOhm]']/1e3
        
        Ibvn = bvn(-U_bvr0, xn, T)*qmaxn
        Ibvp = -bvp(U_bvr0, xp, T)*qmaxp
        if U_bvr0 < 0:
            Il, Ir = 0, min(-U_bvr0/r0, min(Ibvn, Ibvp))
        else:
            Il, Ir = max(-U_bvr0/r0, max(Ibvn, Ibvp)), 0
        eta_nl, eta_pl = bvn.inv(Il/qmaxn, xn, T), bvp.inv(-Il/qmaxp, xp, T)
        eta_nr, eta_pr = bvn.inv(Ir/qmaxn, xn, T), bvp.inv(-Ir/qmaxp, xp, T)
        U_Il = eta_pl - eta_nl - Il*r0
        U_Ir = eta_pr - eta_nr - Ir*r0

        if U_Il - U_bvr0 == 0:
            return Il
        elif U_Ir - U_bvr0 == 0:
            return Ir
        else:
            assert (U_Il - U_bvr0)*(U_Ir - U_bvr0) < 0, (
                zn, zp, U_bvr0, (Il, U_Il), (Ir, U_Ir)
            )
        I_scale = max(abs(Il), abs(Ir))
        while Ir - Il > max(tol, tol*I_scale):
            Im = 0.5*(Il + Ir)
            eta_nm, eta_pm = bvn.inv(Im/qmaxn, xn, T), bvp.inv(-Im/qmaxp, xp, T)
            U_Im = eta_pm - eta_nm - Im*r0
            if (U_Il - U_bvr0)*(U_Im - U_bvr0) <= 0:
                Ir, U_Ir = Im, U_Im
            else:
                Il, U_Il = Im, U_Im
        
        return 0.5*(Il + Ir)

    def bv_P2I_bisec(self, zn, zp, Ufix, P, T=T0, tol=1e-4):
        p = self.parameters
        
        bvn, bvp = self.bv_n, self.bv_p
        xn, xp = p['U- [V]'].z2x(zn), p['U+ [V]'].z2x(zp)
        qmaxn, qmaxp, r0 = p['N/P']*p['Qmax+ [Ah]'], p['Qmax+ [Ah]'], p['R0 [mOhm]']/1e3

        Imin = self.bv_U2I(zn, zp, p['U_z01 [V]'][1] - Ufix + 0.1) # Max chg current
        Pmin = Imin*p['U_z01 [V]'][1]
        Imax = self.bv_U2I(zn, zp, p['U_z01 [V]'][0] - Ufix - 0.1) # Nax dch current
        Pmax = Imax*p['U_z01 [V]'][0]
        P = np.array(P)
        assert np.all((P <= Pmax)&(P >= Pmin))
        
        zn, zp, Ufix, T = np.array(zn), np.array(zp), np.array(Ufix), np.array(T)
        Il = np.where(P >= 0, 0, Imin)
        Ir = np.where(P >= 0, Imax, 0)
        eta_nl, eta_pl = bvn.inv(Il/qmaxn, xn, T), bvp.inv(-Il/qmaxp, xp, T)
        eta_nr, eta_pr = bvn.inv(Ir/qmaxn, xn, T), bvp.inv(-Ir/qmaxp, xp, T)
        P_Il = Il*(Ufix + eta_pl - eta_nl - Il*r0)
        P_Ir = Ir*(Ufix + eta_pr - eta_nr - Ir*r0)

        assert np.all((P_Il - P)*(P_Ir - P) <= 0), (zn, zp, Ufix, P, (Il, P_Il), (Ir, P_Ir))
        I_scale = np.maximum(np.abs(Il), np.abs(Ir)).max()
        count = 0
        while np.any(Ir - Il > max(tol, tol*I_scale)):
            count += 1
            Im = 0.5*(Il + Ir)
            eta_nm, eta_pm = bvn.inv(Im/qmaxn, xn, T), bvp.inv(-Im/qmaxp, xp, T)
            P_Im = Im*(Ufix + eta_pm - eta_nm - Im*r0)
            
            i = (P_Il - P)*(P_Im - P) <= 0
            Ir = np.where(i, Im, Ir)
            P_Ir = np.where(i, P_Im, P_Ir)
            Il = np.where(i, Il, Im)
            P_Il = np.where(i, P_Il, P_Im)
            
        return 0.5*(Il + Ir)

    bv_U2I = bv_U2I_bisec
    bv_P2I = bv_P2I_nr

    @property
    def bv_n(self):
        p = self.parameters
        return ButlerVolmer(p['Crate0- [h-1]'], p['E- [kJ.mol-1]']*1e3, p['alpha-'])

    @property
    def bv_p(self):
        p = self.parameters
        return ButlerVolmer(p['Crate0+ [h-1]'], p['E+ [kJ.mol-1]']*1e3, p['alpha+'])

    @ax_legend_grid
    def plot_eta_n(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'eta- [V]')
        ax.plot(t, du*1e3, 'b', label=f'eta-: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='NE over-potential [mV]')
        return ax

    @ax_legend_grid
    def plot_eta_p(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'eta+ [V]')
        ax.plot(t, du*1e3, 'b', label=f'eta+: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='PE over-potential [mV]')
        return ax

    @ax_legend_grid
    def plot_eta_np(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'eta+ [V]') - self.sol2dvar(sol, 'eta- [V]')
        ax.plot(t, du*1e3, 'b', label=f'eta: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='Cell kinetic over-potential [mV]')
        return ax

    def plots_upolar(self, sol, *, xlabel='Time [h]'):
        fig, axs = plt.subplots(3, 2, figsize=[10, 8], sharex='col')
        self.plot_ucell(sol, xlabel=xlabel, ax=axs[0, 0])
        self.plot_upolar(sol, xlabel=xlabel, ax=axs[0, 1])
        self.plot_du_r0(sol, xlabel=xlabel, ax=axs[1, 0])
        self.plot_du_rc1(sol, xlabel=xlabel, ax=axs[1, 1])
        self.plot_eta_n(sol, xlabel=xlabel, ax=axs[2, 0])
        self.plot_eta_p(sol, xlabel=xlabel, ax=axs[2, 1])
        for i in range(2):
            for j in range(2):
                axs[i, j].set_xlabel(None)
        return axs

@Make_ECM_V
class OCP_R0RC_BV_V(OCP_R0RC_BV):
    dydt = OCP_R0RC_V.dydt

    def U2I(self, y, U, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Uocv = self.yI2dvar(y, np.nan, 'Uocv [V]', dvars)
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        return self.bv_U2I_bisec_scalar(y[0], y[1], U - Uocv - Urc1)
    

class OCP_R0RC_BV_CS(OCP_R0RC_BV):
    state_vars = [
        'z-',
        'z+',
        'zs-',
        'zs+',
        'I_R1 [A]',
    ]

    num_z = 4
    
    default_parameters = {
        'U- [V]': pyocv.OCP(pyocv.mcmb_plett2015, u_z01=[3., 0.]),
        'U+ [V]': pyocv.OCP(pyocv.lfp_plett2015, u_z01=[4.6, 2.4]),
        'U_z01 [V]': None,
        'Qmax+ [Ah]': 1.,
        'N/P': 1.1,
        'R0 [mOhm]': 50.,
        'R1 [mOhm]': 50.,
        'tau1 [s]': 200.,
        'Crate0- [h-1]': 3.,
        'E- [kJ.mol-1]': 0.,
        'alpha-': 0.5,
        'Crate0+ [h-1]': 3.,
        'E+ [kJ.mol-1]': 0.,
        'alpha+': 0.5,
        'beta-': 1.01,
        'tau_cs- [s]': 200.,
        'beta+': 1.01,
        'tau_cs+ [s]': 200.,
        'z-ini': 0.9,
        'z+ini': 0.,
        'zs-ini': 0.9,
        'zs+ini': 0.,
        'I_R1ini [A]': 0.,
    }

    def U2I(self, y, U, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        Usp = self.yI2dvar(y, np.nan, 'Us+ [V]', dvars)
        Usn = self.yI2dvar(y, np.nan, 'Us- [V]', dvars)
        return self.bv_U2I(y[2], y[3], U - (Usp - Usn) - Urc1)

    def P2I(self, y, P, dvars=None):
        dvars = {} if dvars is None else dvars
        p = self.parameters
        Urc1 = self.yI2dvar(y, np.nan, 'dU-RC1 [V]', dvars)
        Usp = self.yI2dvar(y, np.nan, 'Us+ [V]', dvars)
        Usn = self.yI2dvar(y, np.nan, 'Us- [V]', dvars)
        Ufix = (Usp - Usn) + Urc1
        return self.bv_P2I(y[2], y[3], Ufix, P)

    def dydt(self, t, y, It=None, Ut=None, dvars=None):
        dvars = {} if dvars is None else dvars
        I = self.U2I(y, Ut(t), dvars) if It is None else It(t)
        p = self.parameters
        return np.array([
            -I/(p['N/P']*p['Qmax+ [Ah]']*3600),
            I/(p['Qmax+ [Ah]']*3600),
            -p['beta-']*I/(p['N/P']*p['Qmax+ [Ah]']*3600) - (y[2] - y[0])/p['tau_cs- [s]'],
            p['beta+']*I/(p['Qmax+ [Ah]']*3600) - (y[3] - y[1])/p['tau_cs+ [s]'],
            (I - y[4])/p['tau1 [s]'],
        ])

    def scale_qmax(self, fac):
        p = self.parameters
        p['Qmax+ [Ah]'] *= fac
        p['tau1 [s]'] *= fac
        p['Crate0- [h-1]'] /= fac
        p['Crate0+ [h-1]'] /= fac
        p['tau_cs- [s]'] *= fac
        p['tau_cs+ [s]'] *= fac
    
    der_vars = {
        'U- [V]': lambda p, y, I, v: p['U- [V]'](y[0]),
        'U+ [V]': lambda p, y, I, v: p['U+ [V]'](y[1]),
        'Uocv [V]': lambda p, y, I, v: v('U+ [V]') - v('U- [V]'),
        'Us- [V]': lambda p, y, I, v: p['U- [V]'](y[2]),
        'Us+ [V]': lambda p, y, I, v: p['U+ [V]'](y[3]),
        'Li- [Ah]': lambda p, y, I, v: y[0]*p['N/P']*p['Qmax+ [Ah]'],
        'Li+ [Ah]': lambda p, y, I, v: y[1]*p['Qmax+ [Ah]'],
        'Li [Ah]': lambda p, y, I, v: v('Li- [Ah]') + v('Li+ [Ah]'),
        'Li/P': lambda p, y, I, v: v('Li [Ah]')/p['Qmax+ [Ah]'],
        'dU-R0 [V]': lambda p, y, I, v: -I*(p['R0 [mOhm]']/1e3),
        'dU-RC1 [V]': lambda p, y, I, v: -y[4]*(p['R1 [mOhm]']/1e3),
        'eta- [V]': lambda p, y, I, v: ButlerVolmer(
            p['Crate0- [h-1]'], p['E- [kJ.mol-1]']*1e3, p['alpha-']
        ).inv(I/(p['N/P']*p['Qmax+ [Ah]']), p['U- [V]'].z2x(y[2])),
        'eta+ [V]': lambda p, y, I, v: ButlerVolmer(
            p['Crate0+ [h-1]'], p['E+ [kJ.mol-1]']*1e3, p['alpha+']
        ).inv(-I/p['Qmax+ [Ah]'], p['U+ [V]'].z2x(y[3])),
        'dU-cs- [V]': lambda p, y, I, v: v('Us- [V]') - v('U- [V]'),
        'dU-cs+ [V]': lambda p, y, I, v: v('Us+ [V]') - v('U+ [V]'),
        'Uterm [V]': lambda p, y, I, v: (
            v('Us+ [V]') + v('eta+ [V]') - v('Us- [V]') - v('eta- [V]')
            + v('dU-R0 [V]') + v('dU-RC1 [V]')
        ),
        'P-dch [W]': lambda p, y, I, v: I*v('Uterm [V]'),
        'P-irr [W]': lambda p, y, I, v: (
            (I**2)*(p['R0 [mOhm]']/1e3) + (y[4]**2)*(p['R1 [mOhm]']/1e3)
            + I*(v('eta- [V]') - v('eta+ [V]'))
        ),
        'P-rev [W]': lambda p, y, I, v: (
            -I*T0*(p['U+ [V]'].z2dudT(y[1]) - p['U- [V]'].z2dudT(y[0]))
        ),
        'P-heat [W]': lambda p, y, I, v: v('P-irr [W]') + v('P-rev [W]'),
    }

    @ax_legend_grid
    def plot_dz_cs(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        dz = sol.y[2] - sol.y[0]
        ax.plot(t, dz*100, 'r--', label=f'dz-: {dz[0]*100:.1f}%->{dz[-1]*100:.1f}%')
        dz = sol.y[3] - sol.y[1]
        ax.plot(t, dz*100, 'r:', label=f'dz+: {dz[0]*100:.1f}%->{dz[-1]*100:.1f}%')
        set_ax(ax, xlabel=xlabel, title='Shell-core SOC diff [%]')
        return ax

    @ax_legend_grid
    def plot_du_csn(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'dU-cs- [V]')
        ax.plot(t, du*1e3, 'b', label=f'dU_cs-: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='NE core-shell polar [mV]')
        return ax

    @ax_legend_grid
    def plot_du_csp(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'dU-cs+ [V]')
        ax.plot(t, du*1e3, 'b', label=f'dU_cs+: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='PE core-shell polar [mV]')
        return ax

    @ax_legend_grid
    def plot_du_csnp(self, sol, *, xlabel='Time [h]', ax=None):
        t = sec2t(sol.t, xlabel)
        du = self.sol2dvar(sol, 'dU-cs+ [V]') - self.sol2dvar(sol, 'dU-cs- [V]')
        ax.plot(t, du*1e3, 'b', label=f'dU_cs: {du[0]*1e3:.0f}mV->{du[-1]*1e3:.0f}mV')
        set_ax(ax, xlabel=xlabel, title='Cell core-shell polar [mV]')
        return ax

    def plots_upolar(self, sol, *, xlabel='Time [h]'):
        fig, axs = plt.subplots(4, 2, figsize=[10, 11], sharex='col')
        self.plot_ucell(sol, xlabel=xlabel, ax=axs[0, 0])
        self.plot_upolar(sol, xlabel=xlabel, ax=axs[0, 1])
        self.plot_du_r0(sol, xlabel=xlabel, ax=axs[1, 0])
        self.plot_du_rc1(sol, xlabel=xlabel, ax=axs[1, 1])
        self.plot_eta_n(sol, xlabel=xlabel, ax=axs[2, 0])
        self.plot_eta_p(sol, xlabel=xlabel, ax=axs[2, 1])
        self.plot_du_csn(sol, xlabel=xlabel, ax=axs[3, 0])
        self.plot_du_csp(sol, xlabel=xlabel, ax=axs[3, 1])
        for i in range(3):
            for j in range(2):
                axs[i, j].set_xlabel(None)
        return axs


class Simulation:
    def __init__(self, model, y0=None, t0=0):
        self.model = model
        self.y0 = y0
        self.t0 = t0
        self.sols = []
        
    def run(self, dt, I=None, U=None, P=None, Ucut=None, Icut=None, solve='ode'):
        y0 = self.y0 if self.sols == [] else self.sols[-1].y[:, -1]
        t0 = self.t0 if self.sols == [] else self.sols[-1].t[-1]

        assert (I is not None) + (U is not None) + (P is not None) == 1
        I_step, U_step, P_step = I, U, P
        I = (lambda t: I_step(t - t0)) if callable(I) else I
        U = (lambda t: U_step(t - t0)) if callable(U) else U
        P = (lambda t: P_step(t - t0)) if callable(P) else P
        
        if solve == 'int':
            sol = self.model.int_dydt(t0 + dt, y0, I=I, U=U, P=P, Ucut=Ucut, Icut=Icut)
        elif solve == 'ode':
            sol = self.model.solve_ivp(
                [t0, t0+dt], y0, I=I, U=U, P=P, Ucut=Ucut, Icut=Icut, max_step=dt/50,
            )
        else:
            raise Exception(f'Invalid solve option: {solve}')
        self.sols.append(sol)
        
    def run_prot(self, prot, solve='ode'):
        solve = [solve]*len(prot) if not isinstance(solve, (list, tuple)) else solve
        for p, s in zip(prot, solve):
            dch = -1 if p[0] == 'C' else 1
            if p[1] == 'CC':
                self.run(p[3], I=lambda t: p[2]*dch, Ucut=p[4], solve=s)
            elif p[1] == 'CV':
                self.run(p[3], U=lambda t: p[2], Icut=p[4], solve=s)
            elif p[1] == 'C':
                self.run(p[3], I=p[2], Ucut=p[4], solve=s)
            elif p[1] == 'V':
                self.run(p[3], U=p[2], Icut=p[4], solve=s)
            elif p[1] == 'P':
                self.run(p[3], P=p[2], Ucut=p[4], solve=s)
            else:
                raise Exception(f'Invalid protocol: {p}')
        
    def stack_sols(self, ind=None, ends_only=False):
        sol = self.sols[0].__class__()
        sol.dvars = {}
        sols = [self.sols[i] for i in ind] if ind is not None else self.sols
        if ends_only:
            sol.y = np.hstack([sols[0].y[:,[0]]] + [s.y[:,[-1]] for s in sols])
            sol.t = np.hstack([sols[0].t[0]] + [s.t[-1] for s in sols])
            sol.I = np.hstack([sols[0].I[0]] + [s.I[-1] for s in sols])
            sol.U = np.hstack([sols[0].U[0]] + [s.U[-1] for s in sols])
        else:
            sol.y = np.hstack([s.y for s in sols])
            sol.t = np.hstack([s.t for s in sols])
            sol.I = np.hstack([s.I for s in sols])
            sol.U = np.hstack([s.U for s in sols])
        return sol
            
    def sol2dvar(self, sol, dv):
        return self.model.sol2dvar(sol, dv)
    
    def sols_stat(self):
        for sol in self.sols:
            self.model.sol_stat(sol)
        self.stat = {key: np.array([sol.stat[key] for sol in self.sols])
                     for key in self.sols[0].stat}
        return self.stat

    def __getattr__(self, attr):
        if attr.startswith(('plot_', 'plots_')):
            if attr.startswith(('plot_step_', 'plots_step_')):
                attr = attr[:5] + attr[10:]
                def plot(sol_i, *, step_t=True, **kwargs):
                    sol = self.sols[sol_i]
                    if step_t:
                        t0 = sol.t[0]
                        sol.t -= t0
                        ax = getattr(self.model, attr)(sol, **kwargs)
                        sol.t += t0
                        return ax
                    else:
                        return getattr(self.model, attr)(sol, **kwargs)
            else:
                def plot(sol, **kwargs):
                    return getattr(self.model, attr)(sol, **kwargs)
            return plot
        else:
            raise AttributeError(f'{self.__class__} object has no attribute "{attr}"')

    @ax_legend_grid
    def plot_steps_uterm_thrp(self, s_ini=0, s_end=-1, *, sgn=None, ax=None):
        sgn = ('dch' if self.sols[s_ini].I[0] >= 0 else 'chg') if sgn is None else sgn
        assert sgn in ('dch', 'chg'), f'Invalid option: sgn={sgn}'
        
        s_end = len(self.sols) + s_end if s_end < 0 else s_end
        dq0 = 0
        for i in range(s_ini, s_end + 1):
            sol = self.sols[i]
            dq = spint.cumulative_trapezoid(
                sol.I if sgn == 'dch' else -sol.I, sol.t/3600, initial=0
            ) + dq0
            ax.plot(dq, sol.U, label=f'Step {i}')
            dq0 = dq[-1]
        set_ax(ax, xlabel=f'Net {sgn} throughput [Ah]', title='Terminal voltage [V]')
        return ax

    @ax_legend_grid
    def plot_cd_polar(self, sc, sd, *, sgn=None, fmt='b-', label='dU', ax=None):
        sc = [sc] if not isinstance(sc, (list, tuple)) else sc
        sd = [sd] if not isinstance(sd, (list, tuple)) else sd
        
        sc, sd = np.array(sc), np.array(sd)
        assert np.all(np.ediff1d(sc) > 0), 'Chg step sequence should be monotone!'
        assert np.all(np.ediff1d(sd) > 0), 'Dch step sequence should be monotone!'
        assert sc[-1] < sd[0] or sd[-1] < sc[0], 'Chg and dch steps should not interlace!'
        dchchg = sd[-1] < sc[0]
        
        sgn = ('dch' if dchchg else 'chg') if sgn is None else sgn
        assert sgn in ('dch', 'chg'), f'Invalid option: sgn={sgn}'

        solc, sold = self.stack_sols(sc), self.stack_sols(sd)
        ahc = spint.cumulative_trapezoid(solc.I, solc.t/3600, initial=0)
        ahd = spint.cumulative_trapezoid(sold.I, sold.t/3600, initial=0)
        
        if dchchg:
            ahc += ahd[-1]
        else:
            ahd += ahc[-1]
        uc = spintp.interp1d(ahc, solc.U, fill_value='extrapolate')(ahd)
        ax.plot(ahd if sgn == 'dch' else -ahd, (uc - sold.U)*1e3, fmt, label=label)
        set_ax(ax, xlabel=f'Net {sgn} throughput [Ah]', title='Chg-dch polarization [mV]')
        return ax
        
    def plot_sols_stat(self, stat, nz=0, ax=None):
        if ax is None:
            fig, ax = plt.subplots(figsize=[4, 2.5])
            
        t = np.array([s.t[-1] for s in self.sols])/3600
        
        ind = np.abs(self.stat[stat]) >= nz
        ax.plot(t[ind], self.stat[stat][ind], '.')
        
        set_ax(ax, title=stat, xlabel='Time [h]', grid=True)
        return ax
    
    def plot_sols_thrp(self, cycle=False, i1=0, ax=None):
        if ax is None:
            fig, ax = plt.subplots(figsize=[4, 2.5])
            
        t = np.array([s.t[-1] for s in self.sols])/3600
        ind = self.stat['Dis only [Ah]'] > 0
        x = t[ind] if not cycle else np.arange(ind.sum()) + 1
        ax.plot(x[i1:], self.stat['Dis only [Ah]'][ind][i1:], 'o', label='dis')
        
        ind = self.stat['Chg only [Ah]'] > 0
        x = t[ind] if not cycle else np.arange(ind.sum()) + 1
        ax.plot(x[i1:], self.stat['Chg only [Ah]'][ind][i1:], 's', label='chg')
        
        set_ax(
            ax, title='Discharge/Charge throughput [Ah]',
            xlabel='Cycle #' if cycle else 'Time [h]',
            legend=True, grid=True
        )
        return ax
    
    def dump_sols(self, sim_name, overwrite=False):
        path = os.path.join('run-data', self.model.__class__.__name__, sim_name)
        if (not os.path.exists(path + '.pkl')) or overwrite:
            with open(path + '.pkl', 'wb') as file:
                pickle.dump(self.sols, file)
            with open(path + '.txt', 'w') as file:
                for k, v in self.model.param.items():
                    file.write(f'{k}: {v}\n')
        else:
            raise Exception('Simulation file already exists!')
            
    def load_sols(self, sim_name):
        path = os.path.join('run-data', self.model.__class__.__name__, sim_name + '.pkl')
        with open(path, 'rb') as file:
            self.sols = pickle.load(file)


class MuteStdout():
    def __enter__(self):
        self.stdout = sys.stdout
        sys.stdout = open(os.devnull, 'w')
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        sys.stdout.close()
        sys.stdout = self.stdout


class Objective():
    def __init__(self, f, npv2str=None, file=None):
        self.f = f
        self.f.info = None
        self.npv2str = ((lambda n, p, v, info=None: f'#{n}, obj={v}: {p}')
                        if npv2str is None else npv2str)
        self.file = file
        
        self.eval = 0
        self.opt = []
        self.all = []
        
    def __call__(self, p, *pargs, **kwargs):
        try:
            v = self.f(p, *pargs, **kwargs)
        except ObjectiveError:
            v = np.inf
            
        self.eval += 1
        print(f'#eval={self.eval} done.', end='\r')
        self.all.append({'n': self.eval, 'p': p, 'v': v, 'info': self.f.info})
        
        if v in (np.nan, np.inf):
            # print(self.npv2str(self.eval, p, v, self.f.info))
            print(v, end=' '*20 + '\r')
            v = np.inf
        elif (self.opt == []) or (v < self.opt[-1]['v']):
            print(self.npv2str(self.eval, p, v, self.f.info), file=self.file)
            self.opt.append(self.all[-1])
        
        return v


class ObjectiveError(Exception):
    def __init__(self, message, p, obj_info):
        super().__init__(message)
        self.p = p
        self.obj_info = obj_info