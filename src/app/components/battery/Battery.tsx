import React from 'react';
import styles from './Battery.module.css';

type BatteryProps = {};

const Battery: React.FunctionComponent<BatteryProps> = (props) => {
  return (
    <div className='flex flex-row'>
      <div className={styles.battery}></div>
      <div className='text-cyan-300 my-auto pl-10 text-4xl'>50%</div>
    </div>
  );
};

export default React.memo(Battery);
