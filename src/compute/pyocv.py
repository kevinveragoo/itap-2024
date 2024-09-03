import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl

import scipy.interpolate as spintp
import scipy.constants as spcon
R = spcon.R
F = spcon.value('Faraday constant')
T0 = spcon.zero_Celsius + 25 # Room temperature in [K]

from utilities import set_ax, set_axis_color, AxPrePost
ax_legend_grid = AxPrePost(legend=True, grid=True)
ax_grid = AxPrePost(grid=True)
ax53_legend_grid = AxPrePost(figsize=[5, 3], legend=True, grid=True)
ax53_grid = AxPrePost(figsize=[5, 3], grid=True)

_dx = 1e-10

def _xzlinspace(x0=0, x1=1, n=1+10**4, avoid_end=True):
    x = np.linspace(x0, x1, n)
    dx = min(_dx, (x1 - x0)/(n - 1)/10) if avoid_end else 0
    x[[0, -1]] = [x0 + dx, x1 - dx]
    return x
    
def _bisec(f, xl, xr, *, fl=None, fr=None, tolx=1e-4, tolf=1e-4):
    assert xl <= xr, f'Left end greater than right end: {xl} > {xr}'
    
    fl = f(xl) if fl is None else fl
    fr = f(xr) if fr is None else fr
    
    assert np.sign(fl) * np.sign(fr) <= 0, (
        f'Same sign on both ends: f({xl})={fl}, f({xr})={fr}'
    )
    while (xr - xl > tolx) or (max(abs(fl), abs(fr)) > tolf):
        xm = (xl + xr)/2
        fm = f(xm)
        if np.sign(fl) * np.sign(fm) <= 0:
            xr, fr = xm, fm
        else:
            xl, fl = xm, fm
            
    return (xl + xr)/2

def _eq_len(ls):
    l = max([len(obj) for obj in ls if isinstance(obj, (list, tuple))] + [1])
    return [obj if isinstance(obj, (list, tuple)) else [obj]*l for obj in ls]
        

class OCPFunc:
    def __init__(self, x2u=None, u2x=None, x2dudT=None,
                 xmin=0, xmax=1, umin=-np.inf, umax=np.inf, name=''):
        assert callable(x2u) or callable(u2x)
        
        if not callable(x2u):
            assert not (np.isinf(umin) or np.isinf(umax))
            self.x2u = lambda x, T=T0, ce=1.: _bisec(
                lambda u: u2x(u, T, ce) - x,
                umin, umax,
            )
        else:
            self.x2u = x2u
        
        if not callable(u2x):
            self.u2x = lambda u, T=T0, ce=1.: _bisec(
                lambda x: x2u(x, T, ce) - u,
                xmin, xmax, fl=umax, fr=umin,
            )
        else:
            self.u2x = u2x

        if x2dudT is None:
            self.x2dudT = lambda x, T=T0, ce=1.: R/F*(np.log(ce) + np.log((1-x)/x))
        else:
            self.x2dudt = x2dudT
            
        self.xmin, self.xmax, self.umin, self.umax = xmin, xmax, umin, umax
        self.name = name
        
    def __call__(self, x, T=T0, ce=1.):
        return self.x2u(x, T, ce)
    
    def __repr__(self):
        return (f'{self.__class__.__name__}({self.name})')
    
    def __str__(self):
        return self.name
    
    
class EntOCP(OCPFunc):
    def __init__(self, u0=0):
        super().__init__(
            x2u=lambda x, T=T0, ce=1.: u0 + R*T/F*(np.log(ce) + np.log((1-x)/x)),
            u2x=lambda u, T=T0, ce=1.: 1/(1 + (1/ce)*np.exp(F/(R*T)*(u - u0))),
            name=f'u0={u0}'
        )
        
        
class EntEnthOCP(OCPFunc):
    def __init__(self, u0=0, h0=0):
        assert h0 <= 2
        super().__init__(
            x2u=lambda x, T=T0, ce=1.:
                u0 + R*T/F*(np.log(ce) + np.log((1-x)/x)) + R*T/F*(h0 * (2*x - 1)),
            name=f'u0={u0}, h0={h0}'
        )
        
        
class RedlichKister(OCPFunc):
    def __init__(self, u0, K, a, xmin=0, xmax=1, name=''):
        a = np.array(a)
        k = np.arange(len(a))
        def x2u(x, T=T0, ce=1.):
            x = np.array(x, ndmin=1) if not isinstance(x, np.ndarray) else x
            assert ((x < 1) & (x > 0)).all(), f"Stoich out of (0, 1) for {self}: {x}"
            u = u0 + R*T/F*(np.log(ce) + np.log((1-x)/x))
            xc = x[:, np.newaxis]
            s1 = ((a*(2*xc - 1)**(k + 1)).sum(axis=-1)
                  - (a[1:]*2*k[1:]*(xc*(1-xc))*(2*xc - 1)**(k[1:] - 1)).sum(axis=-1))
            s2 = (a*(2*xc - 1)**k * (2*(k + 1)*xc**2 -2*(k + 1)*xc + 1)).sum(axis=-1)
            
            return u + (s1 + K*s2)/F/(K*(2*x - 1) + 1)**2

        x = _xzlinspace(xmin, xmax)
        f = spintp.interp1d(x, x2u(x), kind='slinear', fill_value='extrapolate')
        def x2u_intp(x, T=T0, ce=1.):
            x = np.array(x) if not isinstance(x, np.ndarray) else x
            assert ((x <= 1) & (x >= 0)).all(), f"Stoich out of [0, 1] for {self}: {x}"
            return f(x)
            
        super().__init__(x2u=x2u_intp, xmin=xmin, xmax=xmax, name=name)


class RedlichKisterLi(OCPFunc):
    def __init__(self, u0, K, a, xmin=0, xmax=2, name=''):
        a = np.array(a)
        k = np.arange(len(a))
        def x2u(x, T=T0, ce=1.):
            x = np.array(x, ndmin=1) if not isinstance(x, np.ndarray) else x
            assert ((x < 1) & (x > 0)).all(), f"Stoich out of (0, 1) for {self}: {x}"
            u = u0 + R*T/F*(np.log(ce) + np.log((1-x)/x))
            xc = x[:, np.newaxis]
            s1 = ((a*(2*xc - 1)**(k + 1)).sum(axis=-1)
                  - (a[1:]*2*k[1:]*(xc*(1-xc))*(2*xc - 1)**(k[1:] - 1)).sum(axis=-1))
            s2 = (a*(2*xc - 1)**k * (2*(k + 1)*xc**2 -2*(k + 1)*xc + 1)).sum(axis=-1)
            
            return u + (s1 + K*s2)/F/(K*(2*x - 1) + 1)**2

        def x2u_li(x, T=T0, ce=1.):
            x = np.array(x, ndmin=1) if not isinstance(x, np.ndarray) else x
            assert (x > 0).all(), f"Stoich out of (0, inf) for {self}: {x}"
            u = np.zeros_like(x)
            i = (x < 1)
            u[i] = np.maximum(x2u(x[i], T, ce), 0)
            return u

        x = _xzlinspace(xmin, xmax)
        f = spintp.interp1d(x, x2u_li(x), fill_value='extrapolate')
        def x2u_intp(x, T=T0, ce=1.):
            x = np.array(x, ndmin=1) if not isinstance(x, np.ndarray) else x
            assert (x > 0).all(), f"Stoich out of (0, inf) for {self}: {x}"
            return f(x)
            
        super().__init__(x2u=x2u_intp, xmin=xmin, xmax=xmax, name=name)

mcmb_li = RedlichKisterLi(
    u0=-0.4894122, K=1.000052e0,
    a=[1.115732e3, -1.144052e5, -9.895551e4, -8.472647e4, -2.676083e5,
       -4.761692e5, 6.032508e5, 1.867866e6, -1.698309e6, -5.707850e6,
       8.739993e5, 7.780654e6, 1.486486e6, -4.703010e6, -2.275145e6],
    name='mcmb_li',
)


mcmb_plett2015 = RedlichKister(
    u0=-0.4894122, K=1.000052e0,
    a=[1.115732e3, -1.144052e5, -9.895551e4, -8.472647e4, -2.676083e5,
       -4.761692e5, 6.032508e5, 1.867866e6, -1.698309e6, -5.707850e6,
       8.739993e5, 7.780654e6, 1.486486e6, -4.703010e6, -2.275145e6],
    name='mcmb_plett2015',
)

coke_plett2015 = RedlichKister(
    u0=17.37471, K=1.015189e-5,
    a=[3.257341e6, 3.324795e6, 3.293786e6, 3.305070e6, 3.341687e6,
       3.286297e6, 2.786389e6, 2.943793e6, 6.028857e6, 8.242393e6,
       1.365959e6, -1.036909e7, -1.328733e7, -6.890890e6, -1.366119e6],
    name='coke_plett2015',
)

hardcarbon_plett2015 = RedlichKister(
    u0=0.5839445, K=9.896854e-1,
    a=[6.433323e2, 9.277734e4, 1.208039e5, 3.909709e4, 7.042733e4,
       4.527821e5, 9.259981e5, 1.111642e2, -1.853447e6, -3.232663e5,
       3.899277e6, 2.862780e6, -2.837527e6, -4.199996e6, -1.406372e6],
    name='hardcarbon_plett2015',
)

lto_plett2015 = RedlichKister(
    u0=1.596152, K=1.291628e-1,
    a=[-2.730278e3, 5.232911e3, -8.075451e3, -4.993786e3, 3.643875e4,
       1.105087e5, -3.613702e5, -5.025253e5, 1.401392e6, 1.148841e6,
       -2.857197e6, -1.211581e6, 2.819998e6, 4.791029e5, -1.091785e6],
    name='lto_plett2015',
)

lfp_plett2015 = RedlichKister(
    u0=3.407141, K=3.932999e-2,
    a=[-2.244923e3, -2.090675e3, -6.045274e3, -6.046354e3, -1.395210e4,
       4.928595e4, 5.768895e4, -2.706196e5, -2.623973e5, 6.954912e5,
       4.805390e5, -8.818037e5, -4.500675e5, 4.255778e5, 1.278146e5],
    name='lfp_plett2015',
)

lco_plett2015 = RedlichKister(
    u0=-22.76828, K=-2.369024e-4,
    a=[5.166082e6, -5.191279e6, 5.232986e6, -5.257083e6, 5.010583e6,
       -4.520614e6, 7.306952e6, -1.463426e7, 6.705611e6, 3.389416e7,
       -6.352811e7, 3.048793e7, 2.144002e7, -2.773199e7, 8.206452e6],
    xmin=0.35,
    name='lco_plett2015',
)

lmo_plett2015 = RedlichKister(
    u0=4.004463, K=-9.996536e-1,
    a=[2.888073e1, -1.928965e4, 2.751693e4, 2.599759e4, 4.795929e4,
       -2.773488e5, -3.211625e5, 9.984391e5, 1.227530e6, -2.722189e6,
       -1.973511e6, 4.613775e6, 8.188394e5, -4.157314e6, 1.709075e6],
    xmin=0.15,
    name='lmo_plett2015',
)

nca801505_plett2015 = RedlichKister(
    u0=-4.419803, K=1.046644e-4,
    a=[1.545979e6, -1.598187e6, 1.595170e6, -1.605545e6, 1.521194e6,
       -1.645695e6, 1.809373e6, -1.578053e6, 2.032672e6, -2.281842e6,
       -1.678912e6, 2.858489e6, 5.443521e6, -9.459781e6, 3.600413e6],
    xmin=0.15,
    name='nca801505_plett2015',
)

nmc111_plett2015 = RedlichKister(
    u0=3.755472, K=-6.359610e-1,
    a=[-1.306411e3, -5.799521e4, 1.285906e5, -1.418605e5, 1.281969e5,
       -3.281283e5, 8.176398e2, 1.373879e6, 6.511414e5, -7.315831e6,
       4.983891e6, 6.925178e6, -6.123714e6, -3.595215e6, 3.340694e6],
    xmin=0.3,
    name='nmc111_plett2015',
)

        
class EntMulti(OCPFunc):
    def __init__(self, u0, a, dx, name=''):
        u0, a, dx = np.array(u0), np.array(a), np.array(dx)
        def u2x(u, T=T0, ce=1.):
            uc = u[:, np.newaxis] if isinstance(u, np.ndarray) else u
            exp = F/(R*T)*a*(uc - u0)
            exp[exp > 50] = 50
            return (dx/(1 + (1/ce)*np.exp(exp))).sum(axis=-1)
        
        super().__init__(u2x=u2x, xmin=0, xmax=dx.sum(), umin=-1, umax=6, name=name)
        
        
graphite_birkl2017 = EntMulti(
    u0=[0.226, 0.219, 0.173, 0.132, 0.094],
    a=[18.072, 0.165, 1.188, 14.773, 6.690],
    dx=[0.025, 0.112, 0.243, 0.254, 0.365],
    name='graphite_birkl2017',
)

lconco_birkl2017 = EntMulti(
    u0=[5.038, 4.079, 3.936, 3.900, 3.688],
    a=[1.753, 0.178, 0.681, 3.074, 0.470],
    dx=[0.021, 0.523, 0.124, 0.136, 0.178],
    name='lconco_birkl2017',
)

sigraphite_mu2022_z = OCPFunc(x2u=lambda x, T=T0, ce=1.: (
    0.6379 + 0.5416*np.exp(-305.5309*x)
    + 0.044*np.tanh(-(x-0.1958)/0.1088) - 0.1978*np.tanh((x-1.0571)/0.0854)
    - 0.6875*np.tanh((x+0.0117)/0.0529) - 0.0175*np.tanh((x-0.5692)/0.0875)
), name='sigraphite_mu2022_z')

nmc811_mu2022_z = OCPFunc(x2u=lambda x, T=T0, ce=1.:(
    4.1884 - 1.1573*x + 0.1363*np.log(-2.5559*x + 2.5559) + 0.6940*(x**2)
), name='nmc811_mu2022_z')


class OCP:
    def __init__(self, u, x_z01=[0, 1], u_z01=None, wrt_z=False, qmax=None):
        if qmax is not None:
            self.qmax = qmax
        
        assert isinstance(u, OCPFunc)
        self.ocpfunc = u
        if wrt_z:
            self.z2u = u.x2u
            self.u2z = np.vectorize(u.u2x, otypes=[float])
            self.z2dudT = u.x2dudT
            self.zmin = u.xmin
            self.zmax = u.xmax
        else:
            self.x2u = u.x2u
            self.u2x = np.vectorize(u.u2x, otypes=[float])
            self.x2dudT = u.x2dudT
            if u_z01 is not None:
                self.u_z0, self.u_z1 = u_z01
                self.x_z0, self.x_z1 = self.u2x(u_z01)
            else:
                self.x_z0, self.x_z1 = x_z01
                
            self.z2u = lambda z, T=T0, ce=1.: self.x2u(self.z2x(z), T, ce)
            self.u2z = lambda u, T=T0, ce=1.: self.x2z(self.u2x(u, T, ce))
            self.z2dudT = lambda z, T=T0, ce=1.: self.x2dudT(self.z2x(z), T, ce)
            self.zmin = self.x2z(u.xmin)
            self.zmax = self.x2z(u.xmax)
        
    def __call__(self, z, T=T0, ce=1.):
        return self.z2u(z, T, ce)
    
    def __repr__(self):
        return (f'{self.__class__.__name__}(u={repr(self.ocpfunc)}, '
                f'u(z=0)={self(0.):.2f}V, u(z=1)={self(1.):.2f}V)')
    
    def __str__(self):
        return str(self.ocpfunc)
    
    def umean(self):
        return self(_xzlinspace()).mean()

    @ax53_legend_grid
    def plot(self, wrt_x=False, shortlabel=False, *, ax=None):
        x = _xzlinspace(self.z2x(self.zmin), self.z2x(self.zmax)) if wrt_x else _xzlinspace()
        uf = self.x2u if wrt_x else self
        xlabel = r'Li stoichiometry $x^\pm$' if wrt_x else r'Electrode state of charge $z^\pm$'
        
        ax.plot(x, uf(x), label=self if not shortlabel else str(self).split('_')[0].upper())
        if not wrt_x:
            ax.plot([0.001, 0.999], uf(np.array([0.001, 0.999])), 'ro', label='0.1%-99.9%')
            ax.plot([0.01, 0.99], uf(np.array([0.01, 0.99])), 'r+', label='1%-99%')
            ax.plot([0.1, 0.9], uf(np.array([0.1, 0.9])), 'rd', label='10%-90%')
        
        set_ax(ax, xlabel=xlabel, title='Open-circuit potential [V]')
        return ax

    @ax53_grid
    def plot_cutoff(self, *, ax=None): 
        ax.axhline(self.u_z0, c='g', ls='--', label=r'$U_\mathrm{max}^\pm$' f'={self.u_z0:.1f}V')
        ax.axhline(self.u_z1, c='g', ls=':', label=r'$U_\mathrm{min}^\pm$' f'={self.u_z1:.1f}V')
        
        self.plot(wrt_x=True, shortlabel=True, ax=ax)
        
        ax.axvline(self.x_z0, c='r', ls='--', label=r'$x_\mathrm{min}^\pm$' f'={self.x_z0:.2f}')
        ax.axvline(self.x_z1, c='r', ls=':', label=r'$x_\mathrm{max}^\pm$' f'={self.x_z1:.2f}')
        
        ax.legend(fontsize=12, ncols=2)
        return ax
        
    def x2z(self, x):
        return (x - self.x_z0)/(self.x_z1 - self.x_z0)
    
    def z2x(self, z):
        return self.x_z0 + z*(self.x_z1 - self.x_z0)
            
    def dudz(self, z, dz=1e-6):
        zr = np.minimum(z + dz, self.zmax - _dx)
        zl = np.maximum(z - dz, self.zmin + _dx)
        return np.minimum((self(zr) - self(zl))/(zr - zl), -1e-8)

    @ax53_legend_grid
    def plot_dudz(self, wrt_x=False, *, ax=None):
        x = _xzlinspace()
        uf = self.dudx if wrt_x else self.dudz
        xlabel = 'Li stoichiometry x' if wrt_x else r'Electrode state of charge $z^\pm$'
        ax.plot(x, uf(x), label=self)
        set_ax(ax, xlabel=xlabel, title=r'Differential potential $dU_\mathrm{OCP}/dz^\pm$ [V]')
        return ax
        
        
class OCV:
    def __init__(self, un, up, r_n2p=1, zp0=1, znp=None, zn_z01=None, u_z01=None, soclim01=False):
        assert isinstance(un, OCP)
        assert isinstance(up, OCP)
        assert r_n2p > 0
        
        self.un = un
        self.up = up
        if hasattr(self.un, 'qmax') and hasattr(self.up, 'qmax'):
            self.r_n2p = self.un.qmax/self.up.qmax
        else:
            self.r_n2p = r_n2p
            
        if znp is None:
            self.zp0 = zp0
        else:
            self.zp0 = znp[1] + znp[0]*self.r_n2p

        if soclim01:
            self.zn_min = max(0, (self.zp0 - 1)/self.r_n2p)
            self.zn_max = min(1, self.zp0/self.r_n2p)
        else:
            self.zn_min = max(self.un.zmin, (self.zp0 - self.up.zmax)/self.r_n2p) + 1e-8
            self.zn_max = min(self.un.zmax, (self.zp0 - self.up.zmin)/self.r_n2p) - 1e-8
            
        if u_z01 is not None:
            self.u_min, self.u_max = u_z01
            assert self.up(self.zn2zp(self.zn_min)) - self.un(self.zn_min) < self.u_min
            assert self.up(self.zn2zp(self.zn_max)) - self.un(self.zn_max) > self.u_max
            self.zn_z0, self.zn_z1 = self.u2zn(u_z01)
        elif zn_z01 == 'extreme':
            self.zn_z0, self.zn_z1 = self.zn_min, self.zn_max
        elif zn_z01 is not None:
            self.zn_z0, self.zn_z1 = zn_z01
        else:
            # Constrain both electrodes' SOC to [0,1]
            self.zn_z0 = 0 if self.zp0 <= 1 else (self.zp0-1)/self.r_n2p
            self.zn_z1 = 1 if self.r_n2p < self.zp0 else self.zp0/self.r_n2p
            
        if hasattr(self.up, 'qmax'):
            self.qmax = (self.r_n2p*self.up.qmax)*(self.zn_z1 - self.zn_z0)
        elif hasattr(self.un, 'qmax'):
            self.qmax = self.un.qmax*(self.zn_z1 - self.zn_z0)
            
        self._name = f'un={un}, up={up}, r_n2p={r_n2p}, zp0={self.zp0}, u_z01={u_z01}'
            
    def __call__(self, z, T=T0):
        return self.z2u(z, T)
    
    def __repr__(self):
        return (
            f'{self.__class__.__name__}({self._name})'
        )
    
    def __str__(self):
        ne = str(self.un).split('_')[0]
        i = len(ne)
        while (i >= 0) and ('0' <= ne[i - 1] <= '9'):
            i -= 1
        ne = ne[:i].upper()
        
        pe = str(self.up).split('_')[0]
        i = len(pe)
        while (i >= 0) and ('0' <= pe[i - 1] <= '9'):
            i -= 1
        pe = pe[:i].upper()
        
        return (
            f'{pe}-{ne} {self.__class__.__name__}'
        )
    
    def _pe_ne(self):
        return str(self).split()[0].split('-')
        
    def _cellchem(self):
        return str(self).split()[0]
    
    def umean(self):
        return self(_xzlinspace()).mean()
         
    def zn2zp(self, zn):
        return self.zp0 - self.r_n2p*zn
    
    def zp2zn(self, zp):
        return (self.zp0 - zp)/self.r_n2p
    
    def zn2z(self, zn):
        return (zn - self.zn_z0)/(self.zn_z1 - self.zn_z0)
    
    def z2zn(self, z):
        return self.zn_z0 + z*(self.zn_z1 - self.zn_z0)
    
    def z2u(self, z, T=T0):
        return self.zn2u(self.z2zn(z), T)
    
    def zn2u(self, zn, T=T0):
        return self.up(self.zn2zp(zn), T) - self.un(zn, T)

    @ax53_grid
    def plot_znp2u(self, *, ax=None):
        znfull = _xzlinspace(self.zn_z0, self.zn_z1)
        u = self.zn2u(znfull)
        
        zn = _xzlinspace()
        un = self.un(zn)
        
        zp = _xzlinspace()
        znpos = self.zp2zn(zp)
        up = self.up(zp)
        
        pe, ne = str(self).split()[0].split('-')
        
        ax.plot(znpos, up, 'b-.', label=f'PE-{pe}')
        ax.plot(znfull, u, 'b-', label='Full cell')
        
        yl, yu = ax.get_ylim()
        ax.set_ylim(yl - (yu - yl), yu)
        set_ax(ax, xlabel='NE SOC $z^-$', ylabel='PE OCP and cell OCV [V]')
        set_axis_color(ax.yaxis, ax.spines['left'], 'b')
        ax.legend(loc='center left', bbox_to_anchor=[0.1, 0.5], fontsize=14)
        
        axr = ax.twinx()
        axr.plot(zn, un, 'r--', label=f'NE-{ne}')
        
        yl, yu = axr.get_ylim()
        axr.set_ylim(yl, yu + (yu - yl))
        set_ax(axr, ylabel='NE OCP [V]')
        set_axis_color(axr.yaxis, axr.spines['right'], 'r')
        axr.legend(loc='center right', fontsize=14)
        
        axr.spines['left'].set_color('b')
        
        axt = ax.secondary_xaxis('top', functions=(self.zn2zp, self.zp2zn))
        set_ax(axt, xlabel=f'PE SOC $z^+$ (N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f})')
        
        return ax

    @ax53_grid
    def plot_xnp2u(self, *, ax=None):
        z = _xzlinspace()
        xnfull = self.un.z2x(self.z2zn(z))
        u = self(z)
        
        xn = _xzlinspace()
        un = self.un.x2u(xn)
        
        xp = _xzlinspace()
        xnpos = self.un.z2x(self.zp2zn(self.up.x2z(xp)))
        up = self.up.x2u(xp)
        
        pe, ne = str(self).split()[0].split('-')
        
        ax.plot(xnpos, up, 'b-.', label=f'PE-{pe}')
        ax.plot(xnfull, u, 'b-', label='Full cell')
        
        yl, yu = ax.get_ylim()
        ax.set_ylim(yl - (yu - yl), yu)
        set_ax(ax, xlabel='NE stoichiometry $x^-$', ylabel='PE OCP and cell OCV [V]')
        set_axis_color(ax.yaxis, ax.spines['left'], 'b')
        ax.legend(loc='center left', bbox_to_anchor=[0.1, 0.5], fontsize=14)
        
        axr = ax.twinx()
        axr.plot(xn, un, 'r--', label=f'NE-{ne}')
        
        yl, yu = axr.get_ylim()
        axr.set_ylim(yl, yu + (yu - yl))
        set_ax(axr, ylabel='NE OCP [V]')
        set_axis_color(axr.yaxis, axr.spines['right'], 'r')
        axr.legend(loc='center right', fontsize=14)
        
        axr.spines['left'].set_color('b')
        
        axt = ax.secondary_xaxis('top', functions=(
            lambda xn: self.up.z2x(self.zn2zp(self.un.x2z(xn))),
            lambda xp: self.un.z2x(self.zp2zn(self.up.x2z(xp)))
        ))
        set_ax(axt, xlabel=f'PE stoich $x^+$ (N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f})')
        
        return ax

    @ax53_legend_grid
    def plot_znp2du(self, *, ax=None):
        zn = _xzlinspace()
        dun = self.un.dudz(zn)
        
        zp = _xzlinspace()
        znpos = self.zp2zn(zp)
        dup = self.up.dudz(zp)
        
        pe, ne = str(self).split()[0].split('-')
        
        ax.plot(znpos, -dup, 'b-.', label=f'PE-{pe}')
        ax.plot(zn, -dun, 'r--', label=f'NE-{ne}')
        ax.set_ylim(0, 4)
        set_ax(ax, xlabel='NE SOC $z^-$', ylabel='-dOCP/dz [V]')
        
        axt = ax.secondary_xaxis('top', functions=(self.zn2zp, self.zp2zn))
        set_ax(axt, xlabel=f'PE SOC $z^+$ (N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f})')
        return ax

    @ax53_legend_grid
    def plot_z2u(self, *, ax=None):
        z = _xzlinspace()
        u = self(z)
        ax.plot(z, u, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        set_ax(ax, xlabel='Cell state of charge $z$',
               title=f'{self} [V], mean={self.umean():.2f}V')
        return ax

    @AxPrePost(figsize=[4, 3], grid=True)
    def plot_znp2u_sq(self, fill=False, *, ax=None):
        zn = _xzlinspace(self.un.zmin, self.un.zmax, n=101)
        zp = _xzlinspace(self.up.zmin, self.up.zmax, n=101)
        u = self.up(zp)[:, np.newaxis] - self.un(zn)
            
        pe, ne = self._pe_ne()
        
        axct = ax.contourf if fill else ax.contour
        ct = axct(zn, zp, u, np.arange(self.u_min, self.u_max+1e-8, 0.1), cmap='plasma')
        plt.colorbar(ct, ax=ax)
        ax.axis('equal')
        set_ax(ax, xlabel=fr'NE ({ne}) SOC $z^-$', ylabel=fr'PE ({pe}) SOC $z^+$',
               title=fr'{self} $U(z^-, z^+)$ [V]')
        return ax
    
    def plot_znp2u_sq2(self, fill=False):
        zn = _xzlinspace(self.un.zmin, self.un.zmax, n=101)
        zp = _xzlinspace(self.up.zmin, self.up.zmax, n=101)
        u = self.up(zp)[:, np.newaxis] - self.un(zn)
        
        fig, axs = plt.subplots(
            2, 2, figsize=[7, 7],
            gridspec_kw = {'width_ratios': [1, 2], 'height_ratios': [2, 1]}, 
        )
        
        pe, ne = self._pe_ne()
        
        ax = axs[0, 1]
        axct = ax.contourf if fill else ax.contour
        ct = axct(zn, zp, u, np.arange(self.u_min, self.u_max+1e-8, 0.1), cmap='plasma')
        plt.colorbar(ct, ax=axs[1, 0], fraction=0.4, aspect=5)
        ax.set_xlim([-0.05, 1.05])
        ax.set_ylim([0, 1])
        ax.xaxis.set_ticklabels([])
        ax.yaxis.set_ticklabels([])
        set_ax(ax, xlabel=fr'NE ({ne}) SOC $z^-$', ylabel=fr'PE ({pe}) SOC $z^+$',
                title=r'Cell OCV $U=U^+(z^+)-U^-(z^-)$ [V]', grid=True)
        
        ax = axs[1, 1]
        # ax.sharex(axs[0, 1])
        zn2 = _xzlinspace()
        ax.plot(zn2, self.un(zn2), 'r', label=fr'{ne} OCP $U^-$ [V]')
        ax.set_xlim([-0.05, 1.05])
        # ax.xaxis.tick_top()
        set_ax(ax, legend=True, grid=True)
        
        ax = axs[0, 0]
        # ax.sharey(axs[0, 1])
        ax.plot(self.up(zp), zp, 'b', label=fr'{pe} OCP $U^+$ [V]')
        ax.set_ylim([0, 1])
        ax.set_xlim([self.up.u_z1-0.1, self.up.u_z0+0.1])
        ax.invert_xaxis()
        ax.xaxis.set_major_locator(plt.MaxNLocator(4))
        # ax.yaxis.tick_right()
        set_ax(ax, title=fr'{pe} OCP $U^+$ [V]', grid=True)
        
        axs[1, 0].set_visible(False)
        
        return axs

    @AxPrePost(figsize=[4, 3])
    def plot_zn2zp(self, rzs=None, upright=[1, 1], *, ax=None):
        if rzs is None:
            rzs = [(self.r_n2p, self.zp0)]
            lnst = '+-'
        else:
            lnst = '+-'
            
        pe, ne = self._pe_ne()
            
        for r, z in rzs:
            ocv = OCV(self.un, self.up, r_n2p=r, zp0=z, u_z01=[self.u_min, self.u_max])
            ax.plot([ocv.zn_z0, ocv.zn_z1],
                    [ocv.zn2zp(ocv.zn_z0), ocv.zn2zp(ocv.zn_z1)],
                    lnst, label=f'{r:.1f}, {z:.1f}')
        
        set_ax(ax, xlabel=fr'NE ({ne}) SOC $z^-$', ylabel=fr'PE ({pe}) SOC $z^+$')
        ax.legend(loc='upper right', bbox_to_anchor=upright)
        return ax
    
    def u2zn(self, u):
        return np.vectorize(lambda u: _bisec(
            lambda zn: self.zn2u(zn) - u,
            self.zn_min, self.zn_max,
        ), otypes=[float])(u)
        
    def u2z(self, u):
        return self.zn2z(self.u2zn(u))
    
    def qd2z(self, qd):
        return 1 - qd/self.qmax
    
    def z2qd(self, z):
        return (1 - z)*self.qmax
    
    def qc2z(self, qc):
        return qc/self.qmax
    
    def z2qc(self, z):
        return z*self.qmax
    
    def qd2u(self, qd):
        return self(self.qd2z(qd))
    
    def qc2u(self, qc):
        return self(self.qc2z(qc))

    def qmax_ucut(self, qmax_p=None, qmax_n=None, ucuts=None):
        if (qmax_p is None) and (qmax_n is None):
            if hasattr(self.up, 'qmax'):
                qmax_n = self.r_n2p*self.up.qmax
            elif hasattr(self.un, 'qmax'):
                qmax_n = self.un.qmax
            else:
                raise Exception("One electrode's capacity must be specified!")
        elif (qmax_p is not None) and (qmax_n is not None):
            raise Exception("Only one electrode's capacity can be specified!")
        elif (qmax_p is not None):
                qmax_n = self.r_n2p*qmax_p

        if ucuts is None:
            if hasattr(self, 'u_min') and hasattr(self, 'u_max'):
                ucuts = [self.u_min, self.u_max]
            else:
                raise Exception('Cutoff voltage unspecified!')
        
        assert ucuts[0] < ucuts[1]
        zn_min, zn_max = self.u2zn(ucuts)
        return qmax_n*(zn_max - zn_min)
    
    def cmp_ocv_np(self, r_n2ps, wrt='z', *, ax=None):
        labels = [f'N/P={r:.1f}' for r in r_n2ps]
        title = f'(Li/P={self.zp0:.1f})'
        if wrt in ('qc', 'qd'):
            title = title[:-1] + r', $Q^+_\mathrm{max}$' + f'={self.up.qmax:.1f}Ah)'
        return self.cmp_ocv(
            r_n2ps=r_n2ps, wrt=wrt, labels=labels, title=title, ax=ax
        )
    
    def cmp_ocv_zp0(self, zp0s, wrt='z', *, ax=None):
        labels = ['Li/P=%.1f' % z for z in zp0s]
        title = f'(N/P={self.r_n2p:.1f})'
        if wrt in ('qc', 'qd'):
            title = title[:-1] + r', $Q^+_\mathrm{max}$' + f'={self.up.qmax:.1f}Ah)'
        return self.cmp_ocv(
            zp0s=zp0s, wrt=wrt, labels=labels, title=title, ax=ax
        )
    
    def cmp_ocv(self, r_n2ps=None, zp0s=None, wrt='z', labels=None, title=None, *, ax=None):
        r_n2ps = self.r_n2p if r_n2ps is None else r_n2ps
        zp0s = self.zp0 if zp0s is None else zp0s
        r_n2ps, zp0s = _eq_len([r_n2ps, zp0s])
        
        if labels is None:
            labels = [f'{r:.1f}, {z:.1f}' for r, z in zip(r_n2ps, zp0s)]
            if title is None:
                if wrt in ('qc', 'qd'):
                    title = r'(N/P, Li/P, $Q^+_\mathrm{max}=$' f'{self.up.qmax:.1f}Ah)'
                else:
                    title = '(N/P, Li/P)'
        
        if hasattr(self, 'u_max'):
            kwargs = {'u_z01': (self.u_min, self.u_max)}
        else:
            kwargs = {'zn_z01': (self.zn_z0, self.zn_z1)}
        
        ocvs, xzs = [], []
        for r_n2p, zp0 in zip(r_n2ps, zp0s):
            ocv = OCV(self.un, self.up, r_n2p=r_n2p, zp0=zp0, **kwargs)
            if wrt == 'zn':
                ocvs.append(ocv.zn2u)
                xzs.append(_xzlinspace(ocv.zn_z0, ocv.zn_z1))
            elif wrt == 'qc':
                ocvs.append(ocv.qc2u)
                xzs.append(_xzlinspace(*ocv.z2qc(ocv.zn2z(np.array([ocv.zn_z0, ocv.zn_z1])))))
            elif wrt == 'qd':
                ocvs.append(ocv.qd2u)
                xzs.append(_xzlinspace(*ocv.z2qd(ocv.zn2z(np.array([ocv.zn_z1, ocv.zn_z0])))))
            else:
                ocvs.append(ocv)
                xzs.append(_xzlinspace())
        
        xlabels = {
            'zn': r'NE state of charge $z^-$',
            'qc': 'Cell charge count [Ah]',
            'qd': 'Cell discharge count [Ah]',
            'z': r'Cell state of charge $z$'
        }
        return self.__class__.cmp_ocvs(
            ocvs, labels, xzs, xlabel=xlabels[wrt],
            title='OCV [V]' + ('' if title is None else ' ' + title), ax=ax,
        )
    
    @staticmethod
    @ax53_legend_grid
    def cmp_ocvs(ocvs, labels, xzs=None, *, xlabel='State of charge $z$',
                 title='Open circuit voltage [V]', ax=None):
        xzs = [_xzlinspace()] * len(ocvs) if xzs is None else xzs
        for ocv, lb, xz in zip(ocvs, labels, xzs):
            ax.plot(xz, ocv(xz), label=lb)

        set_ax(ax, xlabel=xlabel, title=title)
        return ax

    @ax53_legend_grid
    def cmp_incq(self, r_n2ps=None, zp0s=None, *, dz=1e-3, wrt='z',
                 labels=None, title=None, ax=None):
        if r_n2ps is None:
            r_n2ps = self.r_n2p
        
        if zp0s is None:
            zp0s = self.zp0
        
        r_n2ps, zp0s = _eq_len([r_n2ps, zp0s])
        
        if labels is None:
            labels = [f'{r:.1f}, {z:.1f}' for r, z in zip(r_n2ps, zp0s)]
            if title is None:
                if wrt == 'qc':
                    title = r'(N/P, Li/P, $Q^+_\mathrm{max}=$' f'{self.up.qmax:.1f}Ah)'
                else:
                    title = '(N/P, Li/P)'

        z = _xzlinspace(n=round(1/dz) + 1)

        max_qmax = -1
        for r_n2p, zp0, label in zip(r_n2ps, zp0s, labels):
            ocv = OCV(self.un, self.up, r_n2p=r_n2p, zp0=zp0, u_z01=(self.u_min, self.u_max))
            dudz, z_new = ocv.z2dudz_samp(z)
            u = np.sort(ocv(z_new))
            if wrt == 'qc':
                qmax = ocv.qmax_ucut()
                max_qmax = max(qmax, max_qmax)
                ax.plot(u, qmax/dudz, label=label)
            else:
                ax.plot(u, 1/dudz, label=label)

        ax.set_ylim([0, 10] if max_qmax < 0 else [0, 10*max_qmax])
        pre = 'dQ/dU [Ah/V]' if wrt == 'qc' else 'dz/dU [1/V]'
        title = pre + ('' if title is None else ' ' + title)
        set_ax(ax, xlabel='Cell OCV [V]', title=title)
        return ax

    @ax53_legend_grid
    def cmp_u_hist(self, r_n2ps=None, zp0s=None, dz=1e-3, labels=None, title=None, ax=None):
        if r_n2ps is None:
            r_n2ps = self.r_n2p
        
        if zp0s is None:
            zp0s = self.zp0
        
        r_n2ps, zp0s = _eq_len([r_n2ps, zp0s])
        
        if labels is None:
            labels = [f'{r:.1f}, {z:.1f}' for r, z in zip(r_n2ps, zp0s)]
            if title is None:
                title = '(N/P, Li/P)'

        z = _xzlinspace(n=round(1/dz) + 1)

        max_qmax = -1
        for r_n2p, zp0, label in zip(r_n2ps, zp0s, labels):
            ocv = OCV(self.un, self.up, r_n2p=r_n2p, zp0=zp0, u_z01=(self.u_min, self.u_max))
            h, edge = ocv.u_hist(dz)
            ax.stairs(h/h.sum()*100, edge, label=label)
            
        title = 'Normalized voltage histogram [%]' + ('' if title is None else ' ' + title)
        set_ax(ax, xlabel='Cell OCV [V]', title=title)
        return ax

    @AxPrePost(figsize=[6, 4], legend=True, grid=True)
    def zpncut_vs_n2p(self, r_n2ps, *, ax=None):
        l = len(r_n2ps)
        zp_umax, zp_umin = np.zeros(l), np.zeros(l)
        zn_umax, zn_umin = np.zeros(l), np.zeros(l)
        for i, r_n2p in enumerate(r_n2ps):
            ocv = OCV(self.un, self.up, r_n2p=r_n2p, zp0=self.zp0,
                      u_z01=[self.u_min, self.u_max])
            zn_umin[i], zn_umax[i] = ocv.u2zn([self.u_min, self.u_max])
            zp_umin[i], zp_umax[i] = ocv.zn2zp(np.array([zn_umin[i], zn_umax[i]]))
        
        ax.plot(r_n2ps, zn_umax, label=r'$z^-$' f'({self.u_max:.1f}V)')
        ax.plot(r_n2ps, zp_umin, label=r'$z^+$' f'({self.u_min:.1f}V)')
        set_ax(ax, xlabel='N/P ratio', ylabel=r'$z^\pm$ at cutoff terminal voltage')
        return ax
    
    def lambda_l(self):
        der_p = self.r_n2p * self.up.dudz(self.zn2zp(self.zn_z0))
        der_n = self.un.dudz(self.zn_z0)
        return der_p/(der_p + der_n)
    
    def lambda_u(self):
        der_p = self.r_n2p * self.up.dudz(self.zn2zp(self.zn_z1))
        der_n = self.un.dudz(self.zn_z1)
        return der_p/(der_p + der_n)
    
    def z2lambda(self, z):
        zn = self.z2zn(z)
        der_p = self.r_n2p * self.up.dudz(self.zn2zp(zn))
        der_n = self.un.dudz(zn)
        return der_p/(der_p + der_n)

    @ax53_legend_grid
    def plot_z2lambda(self, *, ax=None):
        z = _xzlinspace()
        lamb = self.z2lambda(z)
        
        ax.plot(z, lamb, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        title = fr'{str(self).split()[0]} PE DV fraction $\lambda^+$'
        set_ax(ax, xlabel='Cell SOC z', title=title)
        return ax

    @AxPrePost(figsize=[4, 3], grid=True)
    def plot_z2lambda_sq(self, *, ax=None):
        zn = _xzlinspace(self.un.zmin, self.un.zmax, n=101)
        zp = _xzlinspace(self.up.zmin, self.up.zmax, n=101)
        der_p = (self.r_n2p * self.up.dudz(zp))[:, np.newaxis]
        der_n = self.un.dudz(zn)
        l = der_p/(der_p + der_n)
            
        pe, ne = self._pe_ne()
        
        levels = np.linspace(0, 1, 21)
            
        # pcm = ax.pcolormesh(zn, zp, l, cmap='Blues', rasterized=True)
        pcm = ax.contourf(zn, zp, l, cmap='Blues', levels=levels)
        plt.colorbar(pcm, ax=ax)
        ax.axis('equal')
        set_ax(ax, xlabel=fr'NE ({ne}) SOC $z^-$', ylabel=fr'PE ({pe}) SOC $z^+$',
               title=fr'PE DV fraction $\lambda^+$ (N/P={self.r_n2p:.1f})')
        return ax
    
    def plot_z2lambda_sq2(self):
        zn = _xzlinspace(self.un.zmin, self.un.zmax, n=101)
        zp = _xzlinspace(self.up.zmin, self.up.zmax, n=101)
        der_p = (self.r_n2p * self.up.dudz(zp))[:, np.newaxis]
        der_n = self.un.dudz(zn)
        l = der_p/(der_p + der_n)
        
        fig, axs = plt.subplots(
            2, 2, figsize=[7, 7],
            gridspec_kw = {'width_ratios': [1, 2], 'height_ratios': [2, 1]}, 
        )
        
        levels = np.linspace(0, 1, 21)
        
        pe, ne = self._pe_ne()
        
        ax = axs[0, 1]
        # pcm = ax.pcolormesh(zn, zp, l, cmap='Blues', rasterized=True)
        pcm = ax.contourf(zn, zp, l, cmap='Blues', levels=levels)
        plt.colorbar(pcm, ax=axs[1, 0], fraction=0.5, aspect=5)
        ax.set_xlim([-0.05, 1.05])
        ax.set_ylim([0, 1])
        ax.xaxis.set_ticklabels([])
        ax.yaxis.set_ticklabels([])
        set_ax(ax, xlabel=fr'NE ({ne}) SOC $z^-$', ylabel=fr'PE ({pe}) SOC $z^+$',
                title=fr'PE DV fraction $\lambda^+$ (N/P={self.r_n2p:.1f})',
                grid=True)
        
        ax = axs[1, 1]
        # ax.sharex(axs[0, 1])
        zn2 = _xzlinspace()
        ax.plot(zn2, self.un.dudz(zn2), 'r', label=ne + r' $\mathrm{d}U^-/\mathrm{d}z^-$ [V]')
        ax.set_xlim([-0.05, 1.05])
        ax.set_ylim([-2, 0])
        # ax.xaxis.tick_top()
        set_ax(ax, legend=True, grid=True)
        
        ax = axs[0, 0]
        # ax.sharey(axs[0, 1])
        ax.plot(self.up.dudz(zp), zp, 'b', label=pe + r' $\mathrm{d}U^+/\mathrm{d}z^+$ [V]')
        ax.set_ylim([0, 1])
        ax.set_xlim([-2, 0])
        ax.invert_xaxis()
        # ax.yaxis.tick_right()
        set_ax(ax, title=pe + r' $\mathrm{d}U^+/\mathrm{d}z^+$ [V]', grid=True)
        
        axs[1, 0].set_visible(False)
        
        return axs

    def z2dudz(self, z):
        zn = self.z2zn(z)
        der_p = self.r_n2p * self.up.dudz(self.zn2zp(zn))
        der_n = self.un.dudz(zn)
        return -(self.zn_z1 - self.zn_z0)*(der_p + der_n)

    def z2dudz_samp(self, z):
        u = self(z)
        u.sort()
        z_new = 0.5*(z[:-1] + z[1:])
        dudz = (u[1:] - u[:-1])/(z[1:] - z[:-1])
        return dudz, z_new

    @ax53_legend_grid
    def plot_dudz(self, *, ax=None):
        z = _xzlinspace()
        dudz = self.z2dudz(z)
        
        ax.plot(z, dudz, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 5])
        title = r'Differential voltage $\mathrm{d}U/\mathrm{d}z$ [V]'
        set_ax(ax, xlabel='Cell SOC z', title=title)
        return ax

    @ax53_legend_grid
    def plot_dzdu(self, *, ax=None):
        z = _xzlinspace()
        dzdu = 1/self.z2dudz(z)
        
        ax.plot(np.sort(self(z)), dzdu, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 10])
        title = r'Incremental cell SOC $\mathrm{d}z/\mathrm{d}U$ [1/V]'
        set_ax(ax, xlabel='Cell OCV [V]', title=title)
        return ax

    @ax53_legend_grid
    def plot_dudz_samp(self, dz=1e-4, *, ax=None):
        z = _xzlinspace(n=round(1/dz)+1)
        dudz, z = self.z2dudz_samp(z)
        
        ax.plot(z, dudz,# '.', ms=2,
                label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 5])
        title = r'Differential voltage $\mathrm{d}U/\mathrm{d}z$ [V]'
        set_ax(ax, xlabel='Cell SOC z', title=title)
        return ax

    @ax53_legend_grid
    def plot_dzdu_samp(self, dz=1e-4, *, ax=None):
        z = _xzlinspace(n=round(1/dz)+1)
        dudz, z = self.z2dudz_samp(z) 
        
        ax.plot(np.sort(self(z)), 1/dudz,# '.', ms=2,
                label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 10])
        title = r'Incremental cell SOC $\mathrm{d}z/\mathrm{d}U$ [1/V]'
        set_ax(ax, xlabel='Cell OCV [V]', title=title)
        return ax

    @ax53_legend_grid
    def plot_dudq_samp(self, dz=1e-4, *, ax=None):
        z = _xzlinspace(n=round(1/dz)+1)
        dudz, z = self.z2dudz_samp(z)
        qmax = self.qmax_ucut()
        
        ax.plot(z*qmax, dudz/qmax,# '.', ms=2,
                label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 5/qmax])
        title = r'Differential voltage $\mathrm{d}U/\mathrm{d}Q$ [V/Ah]'
        set_ax(ax, xlabel='Charge throughput [Ah]', title=title)
        return ax

    @ax53_legend_grid
    def plot_dqdu_samp(self, dz=1e-4, *, ax=None):
        z = _xzlinspace(n=round(1/dz)+1)
        dudz, z = self.z2dudz_samp(z)
        qmax = self.qmax_ucut()
        
        ax.plot(np.sort(self(z)), qmax/dudz,# '.', ms=2,
                label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        ax.set_ylim([0, 10*qmax])
        title = r'Incremental capacity $\mathrm{d}Q/\mathrm{d}U$ [Ah/V]'
        set_ax(ax, xlabel='Cell OCV [V]', title=title)
        return ax

    @ax53_legend_grid
    def plot_u2z(self, *, ax=None):
        z = _xzlinspace()
        u = np.sort(self(z))
        
        ax.plot(u, z, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        set_ax(ax, xlabel='Cell OCV [V]', title='Cell SOC z(U) as a cumulative dist func')
        return ax

    def u_hist(self, dz=1e-3):
        z = _xzlinspace(n=round(1/dz)+1)
        u = self(z)
        return np.histogram(u, bins=round(1/dz/10)+1)

    @ax53_legend_grid
    def plot_u_hist(self, dz=1e-3, *, ax=None):
        h, edge = self.u_hist(dz)
        ax.stairs(h/h.sum()*100, edge, label=f'N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f}')
        set_ax(ax, xlabel='Cell OCV [V]', title='Normalized voltage histogram [%]')
        return ax
        
    def dr_n2p(self, z=_xzlinspace()):
        dzn_min = -self.zn_z0 * self.lambda_l() / self.r_n2p
        dzn_max = -self.zn_z1 * self.lambda_u() / self.r_n2p
        
        dzn = (1 - z) * dzn_min + z * dzn_max
        dzp = -self.z2zn(z) - self.r_n2p * dzn
        
        dun = self.un.dudz(self.z2zn(z)) * dzn
        dup = self.up.dudz(self.zn2zp(self.z2zn(z))) * dzp
        
        return dzn, dzp, dun, dup, z
    
    def dzp0(self, z=_xzlinspace()):
        dzn_min = self.lambda_l() / self.r_n2p
        dzn_max = self.lambda_u() / self.r_n2p
        
        dzn = (1 - z) * dzn_min + z * dzn_max
        dzp = 1 - self.r_n2p * dzn
        
        dun = self.un.dudz(self.z2zn(z)) * dzn
        dup = self.up.dudz(self.zn2zp(self.z2zn(z))) * dzp
        
        return dzn, dzp, dun, dup, z
    
    def fisher_ocv_z(self, zs, sigu=0.005):
        _, _, dun, dup, _ = self.dr_n2p(zs)
        dudr = dup - dun
        
        _, _, dun, dup, _ = self.dzp0(zs)
        dudz = dup - dun
        
        du = np.c_[dudr, dudz]
        du /= np.array(sigu).reshape(-1, 1)
        fisher = du[:, :, np.newaxis]@du[:, np.newaxis, :]

        try:
            cov = np.linalg.inv(fisher.sum(axis=0))
        except np.linalg.LinAlgError as exception:
            print(exception)
            print(zs)
            cov = np.full((2, 2), np.nan)
        
        return cov, fisher

    def fisher_ocv_qc(self, z_ini, qcs, sigu=0.005):
        zn_ini = self.z2zn(z_ini)
        zp_ini = self.zn2zp(zn_ini)
        lambp_ini = self.z2lambda(z_ini)
        lambn_ini = 1 - lambp_ini
        
        lambp_u = self.lambda_u()
        lambp_l = self.lambda_l()

        qmax = self.qmax
        if hasattr(self.up, 'qmax'):
            qmax_p = self.up.qmax
            qmax_n = self.r_n2p*qmax_p
        else:
            qmax_n = self.un.qmax
            qmax_p = qmax_n/self.r_n2p
            
        zs = z_ini + qcs/qmax
        dudz_p = self.up.dudz(self.zn2zp(self.z2zn(zs)))
        dudz_n = self.un.dudz(self.z2zn(zs))

        shared = qcs/qmax*(self.zn_z1*lambp_u - self.zn_z0*lambp_l)
        dudr = (dudz_p*(-zn_ini*lambn_ini + shared - qcs/qmax_n)
                + dudz_n/self.r_n2p*(zn_ini*lambp_ini + shared))

        shared = qcs/qmax*(lambp_u - lambp_l)
        dudz = (dudz_p*(lambn_ini - shared)
                + dudz_n/self.r_n2p*(-lambp_ini - shared))

        dudq = qcs/qmax*(dudz_p/qmax_p + dudz_n/qmax_n)
        
        du = np.c_[dudr, dudz, dudq]
        du /= np.array(sigu).reshape(-1, 1)
        fisher = du[:, :, np.newaxis]@du[:, np.newaxis, :]

        try:
            cov = np.linalg.inv(fisher.sum(axis=0))
        except np.linalg.LinAlgError as exception:
            print(exception)
            print(z_ini, qcs/qmax)
            cov = np.full((3, 3), np.nan)
        
        return cov, fisher

    def fisher_ocv_qc_allq(self, z_ini, qcs, sigu=0.005):
        zn_ini = self.z2zn(z_ini)
        zp_ini = self.zn2zp(zn_ini)
        lambp_ini = self.z2lambda(z_ini)
        lambn_ini = 1 - lambp_ini
        
        lambp_u = self.lambda_u()
        lambp_l = self.lambda_l()

        qmax = self.qmax
        if hasattr(self.up, 'qmax'):
            qmax_p = self.up.qmax
            qmax_n = self.r_n2p*qmax_p
        else:
            qmax_n = self.un.qmax
            qmax_p = qmax_n/self.r_n2p
            
        zs = z_ini + qcs/qmax
        dudz_p = self.up.dudz(self.zn2zp(self.z2zn(zs)))
        dudz_n = self.un.dudz(self.z2zn(zs))
        
        dudqli = dudz_p*(lambn_ini/qmax_p) - dudz_n*(lambp_ini/qmax_n)
        
        dudqn = (dudz_p*(-zn_ini*lambn_ini/qmax_p)
                 - dudz_n*(-zn_ini*lambp_ini/qmax_n - qcs/qmax_n**2))

        dudqp = (dudz_p*(zn_ini*lambn_ini*self.r_n2p/qmax_p
                         - lambn_ini*self.zp0/qmax_p + qcs/qmax_p**2)
                 - dudz_n*(zn_ini*lambp_ini/qmax_p - lambp_ini*self.zp0/qmax_n))
        
        du = np.c_[dudqli, dudqn, dudqp]
        du /= np.array(sigu).reshape(-1, 1)
        fisher = du[:, :, np.newaxis]@du[:, np.newaxis, :]

        try:
            cov = np.linalg.inv(fisher.sum(axis=0))
        except np.linalg.LinAlgError as exception:
            print(exception)
            print(z_ini, qcs/qmax)
            cov = np.full((3, 3), np.nan)
        
        return cov, fisher
    
    def cmp_soc_windows(self, zs, sigu=0.005, nobs=2, minobs=2):
        r_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        z_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        for i in range(len(zs) - minobs + 1):
            z0 = zs[i]
            for j in range(i + minobs - 1, len(zs)):
                z1 = zs[j]
                zobs = zs[i:j+1] if nobs is None else np.linspace(z0, z1, nobs)
                cov, _ = self.fisher_ocv_z(zobs, sigu=sigu)
                var = np.diag(cov)
                if np.any(var < 0):
                    r_std[j, i] = z_std[j, i] = np.nan
                else:
                    r_std[j, i], z_std[j, i] = np.sqrt(var)
                
        fig, axs = plt.subplots(1, 2, figsize=[7, 3], sharex=True, sharey=True)
        
        vmin = 0.0
        vmax = 0.2
        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
        
        ax = axs[0]
        pcm = ax.pcolormesh(zs*100, zs*100, r_std, cmap='inferno', norm=norm, rasterized=True)
        ax.axis('square')
        obstext = f' ({nobs} obs)' if nobs is not None else ''
        set_ax(ax, xlabel='Lower cell SOC [%]', ylabel='Upper cell SOC [%]',
               title=f'N/P(={self.r_n2p:.1f}) StdErr' + obstext, grid=True)
        
        ax = axs[1]
        pcm = ax.pcolormesh(zs*100, zs*100, z_std, cmap='inferno', norm=norm, rasterized=True)
        ax.axis('square')
        set_ax(ax, xlabel='Lower cell SOC [%]',
               title=f'Li/P(={self.zp0:.1f}) StdErr', grid=True)
        
        plt.colorbar(pcm, ax=axs)
        return axs

    def cmp_qc_windows_rzq(self, zs, sigu=0.005, nobs=None, minobs=3):
        qmax = self.qmax
        r_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        z_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        q_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        for i in range(len(zs) - minobs):
            z0 = zs[i]
            for j in range(i + minobs, len(zs)):
                z1 = zs[j]
                zobs = zs[i+1:j+1] if nobs is None else np.linspace(z0, z1, nobs)
                cov, _ = self.fisher_ocv_qc(z0, (zobs - z0)*qmax, sigu=sigu)
                var = np.diag(cov)
                if np.any(var < 0):
                    r_std[j, i] = z_std[j, i] = q_std[j, i] = np.nan
                else:
                    r_std[j, i], z_std[j, i], q_std[j, i] = np.sqrt(var)
                
        fig, axs = plt.subplots(1, 3, figsize=[10, 3], sharex=True, sharey=True)
        
        vmin = 0.0
        vmax = 0.2
        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
        
        ax = axs[0]
        pcm = ax.pcolormesh(zs*100, zs*100, r_std, cmap='inferno', norm=norm, rasterized=True)
        ax.axis('square')
        obstext =  f' ({nobs} obs)' if nobs is not None else ''
        set_ax(ax, xlabel='Lower cell SOC [%]', ylabel='Upper cell SOC [%]',
                title=f'N/P(={self.r_n2p:.1f}) StdErr' + obstext, grid=True)
        
        ax = axs[1]
        pcm = ax.pcolormesh(zs*100, zs*100, z_std, cmap='inferno', norm=norm, rasterized=True)
        ax.axis('square')
        set_ax(ax, xlabel='Lower cell SOC [%]',
               title=f'Li/P(={self.zp0:.1f}) StdErr', grid=True)
        
        plt.colorbar(pcm, ax=axs[:2])
        
        vmin = 0
        vmax = 100
        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
        
        ax = axs[2]
        pcm = ax.pcolormesh(zs*100, zs*100, q_std*1e3, cmap='inferno',
                            norm=norm, rasterized=True)
        ax.axis('square')
        set_ax(ax, xlabel='Lower cell SOC [%]',
               title=r'$Q_\mathrm{max}$' f'({qmax*1e3:.0f}mAh) Err', grid=True)
        
        plt.colorbar(pcm, ax=axs[2])
        return axs

    def cmp_qc_windows_allq(self, zs, sigu=0.005, nobs=None, minobs=3):
        qmax = self.qmax
        
        if hasattr(self.up, 'qmax'):
            qmax_p = self.up.qmax
            qmax_n = self.r_n2p*qmax_p
        else:
            qmax_n = self.un.qmax
            qmax_p = qmax_n/self.r_n2p
        
        qmax_li = self.zp0*qmax_p
        
        qli_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        qn_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        qp_std = np.full((len(zs), len(zs)), np.nan, dtype=np.float64)
        for i in range(len(zs) - minobs):
            z0 = zs[i]
            for j in range(i + minobs, len(zs)):
                z1 = zs[j]
                zobs = zs[i+1:j+1] if nobs is None else np.linspace(z0, z1, nobs)
                cov, _ = self.fisher_ocv_qc_allq(z0, (zobs - z0)*qmax, sigu=sigu)
                var = np.diag(cov)
                if np.any(var < 0):
                    qli_std[j, i] = qn_std[j, i] = qp_std[j, i] = np.nan
                else:
                    qli_std[j, i], qn_std[j, i], qp_std[j, i] = np.sqrt(var)
                
        fig, axs = plt.subplots(1, 3, figsize=[10, 3], sharex=True, sharey=True)
        
        vmin = 0
        vmax = 100
        norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
        
        ax = axs[0]
        pcm = ax.pcolormesh(zs*100, zs*100, qli_std*1e3, cmap='inferno',
                            norm=norm, rasterized=True)
        ax.axis('square')
        obstext =  f' ({nobs} obs)' if nobs is not None else ''
        title = r'$Q_\mathrm{max}^\mathrm{Li}$' f'({qmax_li*1e3:.0f}mAh) Err' + obstext
        set_ax(ax, xlabel='Lower cell SOC [%]', ylabel='Upper cell SOC [%]',
               title=title, grid=True)
        
        ax = axs[1]
        pcm = ax.pcolormesh(zs*100, zs*100, qn_std*1e3, cmap='inferno',
                            norm=norm, rasterized=True)
        ax.axis('square')
        set_ax(ax, xlabel='Lower cell SOC [%]',
               title=r'$Q_\mathrm{max}^-$' f'({qmax_n*1e3:.0f}mAh) Err', grid=True)
        
        ax = axs[2]
        pcm = ax.pcolormesh(zs*100, zs*100, qp_std*1e3, cmap='inferno',
                            norm=norm, rasterized=True)
        ax.axis('square')
        set_ax(ax, xlabel='Lower cell SOC [%]',
               title=r'$Q_\mathrm{max}^+$' f'({qmax_p*1e3:.0f}mAh) Err', grid=True)
        
        plt.colorbar(pcm, ax=axs)
        return axs
    
    def fisher_greedy(self, fisher, nobs=None, replace=True):
        count = np.zeros(fisher.shape[0], dtype=np.int32)
        select = []
        f_prev = np.zeros_like(fisher[0])
        detf_max = 0
        
        d = f_prev.shape[0]
        nobs = d if nobs is None else nobs
        
        for i in range(nobs):
            best = -1
            for j, df in enumerate(fisher):
                if replace or (count[j] == 0):
                    f_new = f_prev + df
                    if i + 1 < d:
                        detf = np.sort(np.linalg.eigvals(f_new))[-(i+1):].prod()
                    else:
                        detf = max(np.linalg.det(f_new), 0)
                    detf = detf**(1/d)

                    if detf > detf_max:
                        detf_max = detf
                        best = j
            
            select.append(best)
            count[best] += 1
            f_prev += fisher[best]
            
        return select, f_prev

    @ax_legend_grid
    def plot_greedy_z(self, fisher, select, *, ax=None):
        cov = np.linalg.inv(fisher[select].cumsum(axis=0)[1:])
        r_std = np.sqrt(cov[:, 0, 0])
        z_std = np.sqrt(cov[:, 1, 1])
        nobs = np.arange(2, len(select) + 1, dtype=np.int32)
        
        ax.plot(nobs, r_std, label='N/P')
        ax.plot(nobs, z_std, label='Li/P')
        ax.plot(nobs, np.sqrt(2)*0.5*(r_std[0] + z_std[0])/np.sqrt(nobs),
                label=r'O(1/$\sqrt{n}$)')
        set_ax(ax, xlabel='# OCV observations',
                title=f'StdErr of N/P(={self.r_n2p:.1f}) and Li/P(={self.zp0:.1f})')
        return ax
    
    def dqmax_dq(self):
        ll = self.lambda_l()
        lu = self.lambda_u()
        
        dqli = lu - ll
        dqn = self.zn_z1 * (1 - lu) - self.zn_z0 * (1 - ll)
        dqp = self.zn2zp(self.zn_z0) * ll - self.zn2zp(self.zn_z1) * lu
        
        return dqli, dqn, dqp

    @ax53_legend_grid
    def plot_dznp_drz(self, param, *, ax=None):
        if param == 'r_n2p':
            drz, p_lb = self.dr_n2p, r'r_\mathrm{N/P}'
        elif param == 'zp0':
            drz, p_lb = self.dzp0, 'z^+_0'
        else:
            raise Exception(f'Invalid param: {param}')
            
        dzn, dzp, dun, dup, z = drz()
        
        ax.plot(z, dzn, label=r'$\partial z^-$')
        ax.plot(z, dzp, label=r'$\partial z^+$')
        xlabel = r'Full cell SOC $z$' + f' (N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f})'
        set_ax(ax, xlabel=xlabel, title=r'$\partial z^\pm(z)/\partial ' + p_lb + r'$')
        return ax

    @ax53_legend_grid
    def plot_dunp_drz(self, param, *, ax=None):
        if param == 'r_n2p':
            drz, p_lb = self.dr_n2p, r'r_\mathrm{N/P}'
        elif param == 'zp0':
            drz, p_lb = self.dzp0, 'z^+_0'
        else:
            raise Exception(f'Invalid param: {param}')
            
        dzn, dzp, dun, dup, z = drz()
        
        ax.plot(z, dun, label=r'$\partial U^-$')
        ax.plot(z, dup, label=r'$\partial U^+$')
        ax.plot(z, dup - dun, label=r'$\partial U=\partial U^+ - \partial U^-$')
        xlabel = r'Full cell SOC $z$' + f' (N/P={self.r_n2p:.1f}, Li/P={self.zp0:.1f})'
        set_ax(ax, xlabel=xlabel, title=r'$\partial U^\pm(z)/\partial ' + p_lb + r'$ [V]')
        return ax
        
    def calc_rz_sq(self, r_n2p=[0.7, 1.5], zp0=[0.5, 1.3], n=100):
        v = {
            'rs': np.linspace(*r_n2p, n + 1),
            'zs': np.linspace(*zp0, n + 1),
        }
        vlist = [
            'dqli', 'dqn', 'dqp',
            'znmin', 'znmax', 'zpmin', 'zpmax', 'lu', 'll',
            'u20', 'u40', 'u50', 'u60', 'u80',
        ]
        v.update({vname: np.zeros([len(v['zs']), len(v['rs'])]) for vname in vlist})
        for i, z in enumerate(v['zs']):
            print(i, f'zp0={z:.3f}', end='\r')
            for j, r in enumerate(v['rs']):
                ocv = OCV(self.un, self.up, r_n2p=r, zp0=z, u_z01=[self.u_min, self.u_max])
                v['dqli'][i, j], v['dqn'][i, j], v['dqp'][i, j] = ocv.dqmax_dq()
                v['znmin'][i, j], v['znmax'][i, j] = ocv.zn_z0, ocv.zn_z1
                v['zpmin'][i, j], v['zpmax'][i, j] = ocv.zn2zp(ocv.zn_z1), ocv.zn2zp(ocv.zn_z0)
                v['lu'][i, j], v['ll'][i, j] = ocv.lambda_u(), ocv.lambda_l()
                (v['u20'][i, j], v['u40'][i, j], v['u50'][i, j], v['u60'][i, j],
                 v['u80'][i, j]) = ocv(np.array([0.2, 0.4, 0.5, 0.6, 0.8]))
        print('')
        return v
        
    def plot_rz_dq(self, rz_sq):
        rs, zs = rz_sq['rs'], rz_sq['zs']
        
        fig, axs = plt.subplots(1, 3, figsize=[11, 3], sharey=True)
        
        levels = np.linspace(-1.05, 1.05, 43)
        
        ax = axs[0]
        pcm = ax.contourf(rs, zs, rz_sq['dqli'], levels=levels, cmap='seismic')
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', ylabel=r'Li/P ratio',
               title=r'$\mathrm{d}Q/\mathrm{d}Q^\mathrm{Li}$')
        
        ax = axs[1]
        pcm = ax.contourf(rs, zs, rz_sq['dqn'], levels=levels, cmap='seismic')
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', title=r'$\mathrm{d}Q/\mathrm{d}Q^-$')
        
        ax = axs[2]
        pcm = ax.contourf(rs, zs, rz_sq['dqp'], levels=levels, cmap='seismic')
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', title=r'$\mathrm{d}Q/\mathrm{d}Q^+$')
        
        plt.colorbar(pcm, ax=axs)
        return axs
        
    def plot_rz_zl(self, rz_sq):
        rs, zs = rz_sq['rs'], rz_sq['zs']
                
        fig, axs = plt.subplots(2, 3, figsize=[10, 6], sharex=True, sharey=True)
        
        # vmin = min(self.un.zmin, self.up.zmin)
        # vmax = max(self.un.zmax, self.up.zmax)
        
        vmin = min(rz_sq['znmin'].min(), rz_sq['zpmin'].min())
        vmax = max(rz_sq['znmax'].max(), rz_sq['zpmax'].max())
        
        levels = np.arange(-0.05, 1.06, 0.05)
        
        ax = axs[0, 0]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['znmax'], cmap='BrBG',
        #                     vmin=vmin, vmax=vmax, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['znmax'], cmap='BrBG', levels=levels)
        ax.axis('square')
        set_ax(ax, ylabel=r'Li/P ratio', title=r'$z^-_\mathrm{max}$')
        
        ax = axs[0, 1]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['zpmin'], cmap='BrBG',
        #                     vmin=vmin, vmax=vmax, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['zpmin'], cmap='BrBG', levels=levels)
        ax.axis('square')
        set_ax(ax, title=r'$z^+_\mathrm{min}$')
        
        ax = axs[1, 0]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['znmin'], cmap='BrBG',
        #                     vmin=vmin, vmax=vmax, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['znmin'], cmap='BrBG', levels=levels)
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', ylabel=r'Li/P ratio', title=r'$z^-_\mathrm{min}$')
        
        ax = axs[1, 1]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['zpmax'], cmap='BrBG',
        #                     vmin=vmin, vmax=vmax, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['zpmax'], cmap='BrBG', levels=levels)
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', title=r'$z^+_\mathrm{max}$')
        
        plt.colorbar(pcm, ax=axs[:, :2].flatten())
        
        levels = np.arange(0, 1.01, 0.05)
        
        ax = axs[0, 2]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['lu'], cmap='Blues',
        #                     vmin=0, vmax=1, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['lu'], cmap='Blues', levels=levels)
        ax.axis('square')
        set_ax(ax, title=r'$\lambda^+_\mathrm{u}$')
        
        ax = axs[1, 2]
        # pcm = ax.pcolormesh(rs, zs, rz_sq['ll'], cmap='Blues',
        #                     vmin=0, vmax=1, rasterized=True)
        pcm = ax.contourf(rs, zs, rz_sq['ll'], cmap='Blues', levels=levels)
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', title=r'$\lambda^+_\mathrm{l}$')
        
        plt.colorbar(pcm, ax=axs[:, 2])
        
        return axs
    
    def plot_rz_u(self, rz_sq):
        rs, zs = rz_sq['rs'], rz_sq['zs']
                
        fig, axs = plt.subplots(2, 2, figsize=[7, 6], sharex=True, sharey=True)
        
        ax = axs[0, 0]
        ct = ax.contourf(rs, zs, rz_sq['u20'], cmap='cividis')
        plt.colorbar(ct, ax=ax)
        ax.axis('square')
        set_ax(ax, ylabel=r'Li/P ratio', title='OCV(z=20%) [V]')
        
        ax = axs[0, 1]
        ct = ax.contourf(rs, zs, rz_sq['u40'], cmap='cividis')
        plt.colorbar(ct, ax=ax)
        ax.axis('square')
        set_ax(ax, title='OCV(z=40%) [V]')
        
        ax = axs[1, 0]
        ct = ax.contourf(rs, zs, rz_sq['u60'], cmap='cividis')
        plt.colorbar(ct, ax=ax)
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', ylabel=r'Li/P ratio', title='OCV(z=60%) [V]')
        
        ax = axs[1, 1]
        ct = ax.contourf(rs, zs, rz_sq['u80'], cmap='cividis')
        plt.colorbar(ct, ax=ax)
        ax.axis('square')
        set_ax(ax, xlabel='N/P ratio', title='OCV(z=80%) [V]')
        
        return axs
    
    def calc_rz_uerr(self, r_n2p=[0.7, 1.5], zp0=[0.5, 1.3], n=100):
        rs = np.linspace(*r_n2p, n + 1)
        zs = np.linspace(*zp0, n + 1)
        
        maxe = np.zeros([len(zs), len(rs)])
        rmse = np.zeros([len(zs), len(rs)])
        mae = np.zeros([len(zs), len(rs)])
        mape = np.zeros([len(zs), len(rs)])
        
        ztrue = _xzlinspace(n=101)
        utrue = self(ztrue)
        for (i, z) in enumerate(zs):
            print(i, f'zp0={z:.3f}', end='\r')
            for (j, r) in enumerate(rs):
                ocv = OCV(self.un, self.up, r_n2p=r, zp0=z, u_z01=[self.u_min, self.u_max])
                u = ocv(ztrue)
                maxe[i, j] = np.abs(u - utrue).max()
                rmse[i, j] = np.sqrt(((u - utrue)**2).mean())
                mae[i, j] = np.abs(u - utrue).mean()
                mape[i, j] = np.abs((u - utrue)/utrue).mean()
        print('')
        return {
            'rs': rs,
            'zs': zs,
            'maxe': maxe,
            'rmse': rmse,
            'mae': mae,
            'mape': mape,
        }

    @AxPrePost(figsize=[4, 3], legend=True)
    def plot_rz_uerr(self, rz_uerr, err='rmse', *,
                     xlabel='N/P ratio', ylabel='Li/P ratio', ax=None):
        rs, zs = rz_uerr['rs'], rz_uerr['zs']
        
        levels = 20
        if err == 'maxe':
            ct = ax.contourf(rs, zs, rz_uerr['maxe']*1e3, cmap='Reds', levels=levels)
            title = r'MaxE in OCV $U(z)$ [mV]'
        elif err == 'rmse':
            ct = ax.contourf(rs, zs, rz_uerr['rmse']*1e3, cmap='Reds', levels=levels)
            title = r'RMSE in OCV $U(z)$ [mV]'
        elif err == 'mae':
            ct = ax.contourf(rs, zs, rz_uerr['mae']*1e3, cmap='Reds', levels=levels)
            title = r'MAE in OCV $U(z)$ [mV]'
        elif err == 'mape':
            ct = ax.contourf(rs, zs, rz_uerr['mape']*1e2, cmap='Reds', levels=levels)
            title = r'MAPE in OCV $U(z)$ [%]'
        else:
            raise Exception(f'Invalid err option: {err}')
        
        plt.colorbar(ct, ax=ax)
        ax.plot([self.r_n2p], [self.zp0], 'b*', label='Truth')
        ax.axis('square')
        set_ax(ax, xlabel=xlabel, ylabel=ylabel, title=title)
        return ax
    
    def plot_rz_uerr_all(self, rz_uerr):
        rs, zs = rz_uerr['rs'], rz_uerr['zs']
        
        fig, axs = plt.subplots(2, 2, figsize=[7, 6], sharex=True, sharey=True)
        self.plot_rz_uerr(rz_uerr, err='maxe', ax=axs[0, 0], xlabel=None)
        self.plot_rz_uerr(rz_uerr, err='rmse', ax=axs[0, 1], xlabel=None, ylabel=None)
        self.plot_rz_uerr(rz_uerr, err='mae', ax=axs[1, 0])
        self.plot_rz_uerr(rz_uerr, err='mape', ax=axs[1, 1], ylabel=None)
        return axs

    def demo_ocv_n2p_li2p(self, r_n2p=1.0, zp0=1.0):
        ocv = OCV(self.un, self.up, u_z01=[self.u_min, self.u_max], r_n2p=r_n2p, zp0=zp0)
        
        fig = plt.figure(figsize=[11, 9])
        ax = plt.subplot2grid([11, 9], [0, 4], rowspan=6, colspan=6)
        ocv.plot_znp2u_sq(fill=True, ax=ax)
        ocv.plot_zn2zp(ax=ax)
        
        gs = mpl.gridspec.GridSpec(3, 3, height_ratios=[5, 0.3, 3], width_ratios=[4, 0.3, 3.8])
        ocv.plot_znp2u(ax=fig.add_subplot(gs[2, 0]))
        ocv.plot_z2u(ax=fig.add_subplot(gs[2, 2]))

    def demo_dudz(self, r_n2p=1.0, zp0=1.0):
        ocv = OCV(self.un, self.up, u_z01=[self.u_min, self.u_max], r_n2p=r_n2p, zp0=zp0)
        
        fig, axs = plt.subplots(3, 3, figsize=[11, 7], sharex='row', gridspec_kw={
            'width_ratios': [1, 0.05, 1], 'height_ratios': [1.1, 0.2, 1]
        })
        [axs[i, j].axis('off') for i in range(3) for j in range (3) if (i == 1) or (j == 1)]
        
        ocv.plot_znp2u(ax=axs[0, 0])
        ocv.plot_z2u(ax=axs[2, 0])
        
        ocv.plot_znp2du(ax=axs[0, 2])
        ocv.plot_z2lambda(ax=axs[2, 2])

    def demo_dzunp_drz(self, r_n2p=1.0, zp0=1.0):
        ocv = OCV(self.un, self.up, u_z01=[self.u_min, self.u_max], r_n2p=r_n2p, zp0=zp0)
        
        fig, axs = plt.subplots(2, 2, figsize=[10, 6], sharex='col')
        ocv.plot_dznp_drz('r_n2p', ax=axs[0, 0])
        axs[0, 0].set_xlabel(None)
        ocv.plot_dunp_drz('r_n2p', ax=axs[1, 0])
        
        ocv.plot_dznp_drz('zp0', ax=axs[0, 1])
        axs[0, 1].set_xlabel(None)
        ocv.plot_dunp_drz('zp0', ax=axs[1, 1])
        