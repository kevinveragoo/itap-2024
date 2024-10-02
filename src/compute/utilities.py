import numpy as np
import scipy.integrate as spint
import matplotlib.pyplot as plt

import time


class Timer():    
    def __init__(self):
        self.start_time = time.time()
        
    def tic(self):
        self.start_time = time.time()
        
    def toc(self, text=''):
        self.elapsed_time = time.time() - self.start_time
        
        time_str = ''
        secs = self.elapsed_time
        
        if secs >= 3600:
            time_str += f'{int(secs // 3600)} hrs'
            secs %= 3600
        
        if secs >= 60:
            time_str += f' {int(secs // 60)} mins'
            secs %= 60
        
        time_str += f' {secs:.3g} secs'
        
        print((
            f'[{text}] '
            + 'elapsed time: '
            + time_str.lstrip(' ')
        ).lstrip(' '))
        
        
def set_ax(ax, xlabel=None, ylabel=None, title=None,
            fontsize=14, legend=None, lgcol=1, xscale=None, yscale=None, grid=None):
    ax.tick_params(labelsize=fontsize)
    ax.set_xlabel(xlabel, fontsize=fontsize) if xlabel is not None else None
    ax.set_ylabel(ylabel, fontsize=fontsize) if ylabel is not None else None
    ax.set_title(title, fontsize=fontsize) if title is not None else None
    ax.set_xscale(xscale) if xscale is not None else None
    ax.set_yscale(yscale) if yscale is not None else None
    ax.grid(grid) if grid is not None else None
    if legend is not None:
        ax.legend(fontsize=fontsize, ncol=lgcol) if legend else ax.get_legend().remove()

def set_axis_color(axis, spine, c):
    spine.set_color(c)
    axis.get_label().set_color(c)
    axis.set_tick_params(colors=c)
    # for lb in axis.get_ticklabels():
    #     lb.set_color(c)

class AxPrePost:
    """
    Meta-decorator for plotting functions/methods.
    Each instance is a decorator with a particular default Axes figsize.
    """
    def __init__(self, figsize=[4, 2.5], **kwargs):
        self.figsize = figsize
        self.set_ax_kwargs = kwargs

    def __call__(self, f):
        def plot(*pargs, **kwargs):
            if ('ax' not in kwargs) or (kwargs['ax'] is None):
                kwargs['ax'] = plt.subplots(figsize=self.figsize)[1]
            ax = f(*pargs, **kwargs)
            set_ax(ax, **self.set_ax_kwargs)
            return ax
        return plot


def sec2t(sec, label, t0=None):
    sec = sec + (t0 - sec[0]) if t0 is not None else sec
    if (label is None) or (label == 'Time [h]'):
        return sec/3600
    elif label == 'Time [min]':
        return sec/60
    elif label == 'Time [s]':
        return sec
    else:
        raise Exception(f'Invalid time label: {label}')


def logistic(logit):
    return 1/(1 + np.exp(-logit))
        
def logit(z):
    return -np.log(1/z - 1)

def solve_lin_ode_concoeff_sca(a, bt, t, u0, M=500):
    """
    Solve du/dt = -a*u(t) + b(t) analytically using divide and conquer
    to avoid floating point overflow/underflow in evaluating exp(at) and exp(-at)
    """
    def solve(i0, i1):
        if abs(a*(t[i1 - 1] - t[i0])) <= M:
            exp = np.exp(a*(t[i0:i1] - t[i0]))
            u[i0+1:i1] = spint.cumulative_trapezoid(exp*bt[i0:i1], t[i0:i1])
            u[i0+1:i1] = (u[i0] + u[i0+1:i1])/exp[1:]
        elif i1 - i0 == 2:
            raise Exception(f'Gap t[{i0+1}] - t[{i0}] is too large!')
        else:
            im = (i0 + i1)//2
            solve(i0, im + 1)
            solve(im, i1)

    assert len(t) >= 2
    u = np.zeros_like(t)
    u[0] = u0
    solve(0, len(t))
    return u