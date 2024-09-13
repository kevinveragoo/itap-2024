import React from 'react';
// import GaugeComponent from 'react-gauge-component';
import dynamic from 'next/dynamic';
import { useGlobalContext } from '@/context_store/global_context';
const GaugeComponent = dynamic(() => import('react-gauge-component'), { ssr: false });

//Component with default values

type GaugesProps = {};

const Gauges: React.FunctionComponent<GaugesProps> = (props) => {

  const { result, setResult } = useGlobalContext();

  return (

    <div className='flex flex-row items-center justify-between h-full w-full py-4 px-10'>
      <GaugeItem label='PV Utilisation' unit=' MW' value={result.solarUtilisation} minValue={0} maxValue={10}></GaugeItem>
      {/* <GaugeItem label='PV Cost' unit='$' value={0} minValue={0} maxValue={10}></GaugeItem> */}
      <GaugeItem label='Battery Cost' unit='$' value={result.costBattery} minValue={0} maxValue={10}></GaugeItem>
      <GaugeItem label='Electricity Cost' unit='$' value={result.costGrid} minValue={0} maxValue={10}></GaugeItem>
      <GaugeItem label='Total Cost' unit='$' value={result.costTotal} minValue={0} maxValue={10}></GaugeItem>
    </div>
  );
};

type GaugeItemProps = {
  label: string;
  unit: string;
  value: number;
  minValue: number;
  maxValue: number;
};

const GaugeItem: React.FunctionComponent<GaugeItemProps> = (props) => {
  return (
    <div className='w-1/5'>
      <GaugeComponent
        type='semicircle'
        arc={{
          width: 0.2,
          padding: 0.005,
          cornerRadius: 1,
          // gradient: true,
          subArcs: [
            {
              limit: 2,
              color: '#67e8f9',
              showTick: true,
              tooltip: {
                text: 'Too low temperature!',
              },
              onClick: () => console.log('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
              onMouseMove: () => console.log('BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB'),
              onMouseLeave: () => console.log('CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC'),
            },
            {
              limit: 4,
              color: '#22d3ee',
              showTick: true,
              tooltip: {
                text: 'Low temperature!',
              },
            },
            {
              limit: 6,
              color: '#06b6d4',
              showTick: true,
              tooltip: {
                text: 'OK temperature!',
              },
            },
            {
              limit: 8,
              color: '#0e7490',
              showTick: true,
              tooltip: {
                text: 'High temperature!',
              },
            },
            {
              color: '#164e63',
              tooltip: {
                text: 'Too high temperature!',
              },
            },
          ],
        }}
        pointer={{
          color: '#345243',
          length: 0.8,
          width: 15,
          // elastic: true,
        }}
        labels={{
          valueLabel: { formatTextValue: (value) => (props.unit === '$') ? '$' + value : value + props.unit },
          tickLabels: {
            type: 'outer',
            ticks: [{ value: 13 }, { value: 22.5 }, { value: 32 }],
          },
        }}
        value={props.value}
        minValue={props.minValue}
        maxValue={props.maxValue}
      />
      <div className='w-full text-center pb-2'>{props.label}</div>
    </div>
  );
};

export default React.memo(Gauges);
