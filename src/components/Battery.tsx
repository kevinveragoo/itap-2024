import React from 'react';
import styles from './Battery.module.css';

declare module 'react' {
    interface CSSProperties {
        [key: `--${string}`]: string | number
    }
}

type BatteryProps = {
  fromSOC: number;
  toSOC: number;
};

const Battery: React.FunctionComponent<BatteryProps> = (props) => {
  return <div className={styles.battery} style={{ '--new-battery-soc': `${props.toSOC}%`, '--old-battery-soc': `${props.fromSOC}%` }}></div>;
};

export default React.memo(Battery);
