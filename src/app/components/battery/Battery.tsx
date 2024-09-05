import React from 'react';
import styles from './Battery.module.css';

type BatteryProps = {};

const Battery: React.FunctionComponent<BatteryProps> = (props) => {
  return <div className={styles.battery}></div>;
};

export default React.memo(Battery);
