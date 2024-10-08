import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function customColorClass2Hex(customColorClass: string) {
  const style = getComputedStyle(document.body);
  const hslValue = style.getPropertyValue(customColorClass);

  const hslComponents = hslValue.split(' ');
  let h = Number(hslComponents[0]);
  let s = Number(hslComponents[1].split('%')[0]);
  let l = Number(hslComponents[2].split('%')[0]);
  // console.log(h);
  // console.log(s);
  // console.log(l);

  l /= 100;
  const a = (s * Math.min(l, 1 - l)) / 100;
  const f = (n: number) => {
    const k = (n + h / 30) % 12;
    const color = l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
    return Math.round(255 * color)
      .toString(16)
      .padStart(2, '0'); // convert to Hex and prefix "0" if needed
  };
  return `#${f(0)}${f(8)}${f(4)}`;
}
