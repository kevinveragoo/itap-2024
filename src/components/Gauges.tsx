import React, { useEffect, useState } from 'react';
// import GaugeComponent from 'react-gauge-component';
import dynamic from 'next/dynamic';
import { useGlobalContext } from '@/context_store/global_context';
import { customColorClass2Hex } from '@/lib/utils';
const GaugeComponent = dynamic(() => import('react-gauge-component'), { ssr: false });

type GaugesProps = {};

const Gauges: React.FunctionComponent<GaugesProps> = (props) => {
  const { result, setResult } = useGlobalContext();
  const { timeFrame, setTimeFrame } = useGlobalContext();

  return (
    <div className='flex flex-row items-center justify-between h-full w-full py-4 px-10'>
      <GaugeItem label='Solar Utilisation' unit=' %' value={Number(result.timeseries[timeFrame].solarUtilisation.toFixed(0))} minValue={0} maxValue={100}></GaugeItem>
      <GaugeItem label='Battery Cell Voltage' unit='V' value={result.timeseries[timeFrame].batteryCellVoltage} minValue={2.5} maxValue={4.2}></GaugeItem>
      <GaugeItem label='Battery Charging Power' unit='MW' value={result.timeseries[timeFrame].batteryChargePower} minValue={-1.5} maxValue={1.5}></GaugeItem>
      <GaugeItem label='Battery State Of Charge' unit='%' value={Number(result.timeseries[timeFrame].batterySOC.toFixed(0))} minValue={0} maxValue={100}></GaugeItem>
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
  const { darkMode, setDarkMode } = useGlobalContext();
  const [accentColors, setAccentColors] = useState(['#ffffff', '#ffffff', '#ffffff', '#ffffff']);

  useEffect(() => {
    setTimeout(function () {
      setAccentColors([customColorClass2Hex('--accent-foreground'), customColorClass2Hex('--accent-1'), customColorClass2Hex('--accent-2'), customColorClass2Hex('--accent-3'), customColorClass2Hex('--accent-4')]);
    }, 50);
  }, [darkMode]);

  return (
    <div className='w-1/5 text-foreground'>
      <GaugeComponent
        type='semicircle'
        arc={{
          width: 0.2,
          padding: 0.005,
          cornerRadius: 1,
          // gradient: true,
          subArcs: [
            {
              limit: props.minValue + ((props.maxValue - props.minValue) / 4) * 1,
              color: accentColors[1],
              showTick: true,
              tooltip: {
                text: 'Small!',
              },
              // onClick: () => console.log('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
              // onMouseMove: () => console.log('BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB'),
              // onMouseLeave: () => console.log('CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC'),
            },
            {
              limit: props.minValue + ((props.maxValue - props.minValue) / 4) * 2,
              color: accentColors[2],
              showTick: true,
              tooltip: {
                text: 'Tall!',
              },
            },
            {
              limit: props.minValue + ((props.maxValue - props.minValue) / 4) * 3,
              color: accentColors[3],
              showTick: true,
              tooltip: {
                text: 'Grande!',
              },
            },
            {
              color: accentColors[4],
              tooltip: {
                text: 'Venti!',
              },
            },
          ],
        }}
        pointer={{
          color: darkMode ? '#9ca3af' : '#9ca3af',
          length: 0.8,
          width: 15,
          // elastic: true,
        }}
        labels={{
          valueLabel: { formatTextValue: (value) => (props.unit === '$' ? '$ ' + value + 'k' : value + props.unit), style: { fill: darkMode ? '#fff' : '000' } },
          // tickLabels: {
          //   type: 'outer',
          //   ticks: [{ value: 13 }, { value: 22.5 }, { value: 32 }],
          // },
        }}
        value={props.value}
        minValue={props.minValue}
        maxValue={props.maxValue}
      />
      <div className='w-full text-center pb-2 text-sm 2xl:text-xl'>{props.label}</div>
    </div>
  );
};

export default React.memo(Gauges);
