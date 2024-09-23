import React, { useEffect, useState } from 'react';
import styles from './Battery.module.css';
import { useGlobalContext } from '@/context_store/global_context';
import { customColorClass2Hex } from '@/lib/utils';
import { after } from 'node:test';

declare module 'react' {
  interface CSSProperties {
    [key: `--${string}`]: string | number;
  }
}

type BatteryProps = {
  fromSOC: number;
  toSOC: number;
};

const Battery: React.FunctionComponent<BatteryProps> = (props) => {
  const { darkMode, setDarkMode } = useGlobalContext();
  const [batteryColor, setBatterColor] = useState('#ffffff');
  const [socColor, setSocColor] = useState('#ffffff');
  const [socGradientColor, setSocGradientColor] = useState("ffffff")

  useEffect(()=>{console.log(props.toSOC)}, [props.toSOC])

  useEffect(() => {
    setTimeout(function () {
      setBatterColor(customColorClass2Hex('--accent-2'));
      setSocColor(customColorClass2Hex('--accent-1'));
      setSocGradientColor(`linear-gradient(${customColorClass2Hex('--accent-4')},${customColorClass2Hex('--accent-1')}`);
    }, 50);
  }, [darkMode]);

  return (
    <div>
      <div className={styles.tip} style={{ backgroundColor: `${batteryColor}` }}></div>
      <div className={styles.battery} style={{ border: `10px solid ${batteryColor}` }}>
        <div className={styles.soc} style={{ backgroundColor: `${socColor}`, backgroundImage: props.toSOC > 86 ? `${socGradientColor}` : "", '--new-battery-soc': `${props.toSOC}%`, '--old-battery-soc': `${props.fromSOC}%` }}></div>
      </div>
    </div>
  );
};

export default React.memo(Battery);
