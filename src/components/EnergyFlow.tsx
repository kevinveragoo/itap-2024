import clsx from 'clsx';
import React, { useEffect, useState } from 'react';
import { FaAnglesDown, FaAnglesUp } from 'react-icons/fa6';
import { useGlobalContext } from '../context_store/global_context';
import Battery from './Battery';
import { customColorClass2Hex } from '@/lib/utils';

const PVIcon = (props: { fillColor: string; className?: string }) => (
  <svg xmlns='http://www.w3.org/2000/svg' xmlSpace='preserve' fill={props.fillColor} viewBox='0 -10 100 125' {...props}>
    <switch>
      <g>
        <path fillRule='evenodd' d='M55.5 58.7v9.9h10v9.9h-30v-9.9h10v-9.9h-40l10.7-37.2h68.6l10.7 37.2h-40zM16.2 39.1l-3.7 14.6h21.2l1.6-14.6H16.2zm3.6-14.6-2.7 10.8h18.6L37 24.5H19.8zm38.8 0H41.5l-.8 10.8h18.6l-.7-10.8zm1 14.6H40.4l-1.1 14.6h21.2l-.9-14.6zm21.6-14.6h-18l1.1 10.8h19.6l-2.7-10.8zM64.6 39.1l1.5 14.6h22.3l-3.7-14.6H64.6z' clipRule='evenodd' />
      </g>
    </switch>
  </svg>
);

const BuildingIcon = (props: { fillColor: string; className?: string }) => (
  <svg xmlns='http://www.w3.org/2000/svg' xmlSpace='preserve' fill={props.fillColor} viewBox='0 -10 100 125' {...props}>
    <path d='M76.4 74V27.8c0-.3-.3-.6-.6-.6H55.4c-.3 0-.6.3-.6.6V74H53V20.6c0-.3-.3-.6-.6-.6H23.6c-.3 0-.6.3-.6.6V74h-2.4c-.3 0-.6.3-.6.6v4.8c0 .3.3.6.6.6h58.8c.3 0 .6-.3.6-.6v-4.8c0-.3-.3-.6-.6-.6h-3zm-33-50.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zM35 23.6h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm-8.4-33.6h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zm0 8.4h6v6h-6v-6zM33.2 74v-7.2h9.6V74h-9.6zm24-44.4H74v4.8H57.2v-4.8zm0 7.2H74v4.8H57.2v-4.8zm0 7.2H74v4.8H57.2V44zm0 7.2H74V56H57.2v-4.8zm0 7.2H74v4.8H57.2v-4.8zm6 15.6v-7.2H68V74h-4.8z' />
  </svg>
);

const ElectricTowerIcon = (props: { fillColor: string; className?: string }) => (
  <svg xmlns='http://www.w3.org/2000/svg' xmlSpace='preserve' fill={props.fillColor} viewBox='0 0 297.034 297.034' {...props}>
    <path d='M234.184 130.034a8 8 0 0 0 8-8v-9h2.333a8 8 0 0 0 0-16h-54.333v-24h16v9a8 8 0 0 0 16 0v-9h2.333a8 8 0 0 0 0-16h-37.455L155.423 3.938c-.35-.586-2.215-2.455-2.807-2.808a7.999 7.999 0 0 0-10.968 2.774l-31.676 53.129H72.517a8 8 0 0 0 0 16h1.667v9a8 8 0 0 0 16 0v-9h16v24H52.517a8 8 0 0 0 0 16h1.667v9a8 8 0 0 0 16 0v-9h36v65.574l-30.752 83.898c-15.589 9.245-23.915 21.265-23.915 34.528h194c0-13.199-8.575-25.137-24.021-34.357L190.184 178.6v-65.566h36v9a8 8 0 0 0 8 8zm-85.667 115.392c-18.921 0-37.049 2.808-52.505 7.958l6.744-18.299 45.808-26.228 45.841 26.297 6.787 18.322c-15.494-5.197-33.685-8.05-52.675-8.05zm-26.333-90.243 43.951 25.084-17.812 10.15-26.139-14.946v-20.288zm-3.456 36.561 13.751 7.888-21.112 12.088 7.361-19.976zm45.928 7.9 13.689-7.838 7.382 19.925-21.071-12.087zm-33.951-58.018 43.479-23.179v48.087l-43.479-24.908zm43.479-50.308L143.59 73.034h30.594v18.284zm-25.659-67.702 19.912 33.418h-39.836l19.924-33.418zm-26.341 55.547 30.561 17.871h-30.561V79.163zm28.476 33.871-28.477 15.003v-15.003h28.477z' />
  </svg>
);

type EnergyFlowProps = {};

const EnergyFlow: React.FunctionComponent<EnergyFlowProps> = (props) => {
  const { darkMode, setDarkMode } = useGlobalContext();
  const { result, setResult } = useGlobalContext();
  const { timeFrame, setTimeFrame } = useGlobalContext();
  const { batteryEnergy, setBatteryEnergy } = useGlobalContext();
  const [accentColors, setAccentColors] = useState(['#ffffff', '#ffffff', '#ffffff', '#ffffff']);

  useEffect(() => {
    setTimeout(function () {
      setAccentColors([customColorClass2Hex('--accent-foreground'), customColorClass2Hex('--accent-1'), customColorClass2Hex('--accent-2'), customColorClass2Hex('--accent-3'), customColorClass2Hex('--accent-4')]);
    }, 50);
  }, [darkMode]);

  return (
    <div className='grid grid-cols-8 gap-0 items-stretch h-full'>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='flex w-full h-full'>
          <div className='flex flex-row mt-auto mx-auto pr-14 text-center'>
            <div className='flex'>
              <ElectricTowerIcon className='size-20 mb-6' fillColor={accentColors[3]} />
              <div className='text-accent-3 text-sm mt-6'>{String(result.timeseries[timeFrame].gridPower.toFixed(2)) + ' MW'}</div>
            </div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='flex w-full h-full'>
          <div className='flex flex-row mt-auto mx-auto pr-14 text-center'>
            <div className='flex'>
              <PVIcon className='size-24' fillColor={accentColors[3]} />
              <div className='text-accent-3 text-sm mt-6'>{String(result.timeseries[timeFrame].solarPower.toFixed(2)) + ' MW'}</div>
            </div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className='flex mt-auto pl-2 col-span-2 row-span-11'>
        <Battery fromSOC={(result.timeseries[timeFrame - 1 > 0 ? timeFrame - 1 : 0].batterySOC / 100) * 94} toSOC={(result.timeseries[timeFrame].batterySOC / 100) * 94}></Battery>
        <div className='pl-6 pt-32 text-right'>
          {/* <div className='text-md 2xl:text-2xl text-accent-3'>{String(result.timeseries[timeFrame].batteryCellVoltage.toFixed(2)) + ' V'}</div> */}
          {/* <div className='text-md 2xl:text-2xl text-accent-3'>{String(result.timeseries[timeFrame].batteryChargePower.toFixed(2)) + ' MW'}</div> */}
          <div className='text-md text-accent-3'>{String(result.timeseries[timeFrame].batterySOC.toFixed(0)) + ' %'}</div>
          <div className='text-sm text-accent-3'>{`Capacity: ${batteryEnergy} MWh`}</div>
        </div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='w-full h-full flex'>
          <div className='mx-auto h-full flex'>
            <div className='mx-auto h-full w-4 bg-accent-3'></div>
            <FaAnglesDown className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].gridPower.toFixed(2)) > 0) })} />
            <FaAnglesUp className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].gridPower.toFixed(2)) < 0) })} />
            <div className={clsx('my-auto size-6', { hidden: !(Number(result.timeseries[timeFrame].gridPower.toFixed(2)) === 0) })}></div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='w-full h-full flex'>
          <div className='mx-auto h-full flex'>
            <div className='mx-auto h-full w-4 bg-accent-3'></div>
            <FaAnglesDown className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].solarPower.toFixed(2)) > 0) })} />
            <FaAnglesUp className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].solarPower.toFixed(2)) < 0) })} />
            <div className={clsx('my-auto size-6', { hidden: !(Number(result.timeseries[timeFrame].solarPower.toFixed(2)) === 0) })}></div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className='col-span-6 flex my-auto h-full '>
        <div className='my-auto mx-auto h-full w-5/6 bg-accent-3'></div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='w-full h-full flex'>
          <div className='mx-auto h-full flex'>
            <div className='mx-auto h-full w-4 bg-accent-3'></div>
            <FaAnglesDown className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].loadDemand.toFixed(2)) > 0) })} />
            <FaAnglesUp className={clsx('my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].loadDemand.toFixed(2)) < 0) })} />
            <div className={clsx('my-auto size-6', { hidden: !(Number(result.timeseries[timeFrame].loadDemand.toFixed(2)) === 0) })}></div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='w-full h-full flex'>
          <div className='mx-auto pl-14 h-full flex'>
            <div className='mx-auto h-full w-4 bg-accent-3'></div>
            <FaAnglesDown className={clsx('ml-4 my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].batteryChargePower.toFixed(2)) > 0) })} />
            <FaAnglesUp className={clsx('ml-4 my-auto text-accent-1 size-6', { hidden: !(Number(result.timeseries[timeFrame].batteryChargePower.toFixed(2)) < 0) })} />
            <div className={clsx('ml-4 my-auto size-6', { hidden: !(Number(result.timeseries[timeFrame].batteryChargePower.toFixed(2)) === 0) })}></div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className='row-span-3 '>
        <div className='flex w-full h-full'>
          <div className='flex flex-row mb-auto mx-auto pr-14 text-center'>
            <div className='flex'>
              <BuildingIcon className='size-24' fillColor={accentColors[3]} />
              <div className='text-accent-3 text-sm mt-8'>{String(result.timeseries[timeFrame].loadDemand.toFixed(2)) + ' MW'}</div>
            </div>
          </div>
        </div>
      </div>
      <div className=' '></div>
      <div className='col-span-2 '>
        <div className='flex ml-auto  h-4 w-3/4 bg-accent-3'></div>
      </div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
      <div className=' '></div>
    </div>
  );
};

export default React.memo(EnergyFlow);
