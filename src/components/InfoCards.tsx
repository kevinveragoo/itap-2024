import React, { useEffect, useState } from 'react';
import { useGlobalContext } from '@/context_store/global_context';
import Link from 'next/link';

type InfoCardsProps = {};

const InfoCards: React.FunctionComponent<InfoCardsProps> = (props) => {
  const { result, setResult } = useGlobalContext();

  return (
    <div className='flex flex-row items-center justify-between h-full w-full py-4 px-10'>
      <InfoCard title='Average Solar Utilisation' value={result.solarUtilisation} unit='%'></InfoCard>
      <InfoCard title='One-Off Battery Cost' value={result.costBattery} unit='$k'></InfoCard>
      <InfoCard title='Yearly Grid Electricity Cost' value={result.annualCostGrid} unit='$k'></InfoCard>
      <InfoCard title='Yearly Total Power Cost' value={result.annualCostTotal} unit='$k'></InfoCard>
    </div>
  );
};

type InfoCardProps = {
  title: string;
  unit: string;
  value: number;
};

const InfoCard: React.FunctionComponent<InfoCardProps> = (props) => {
    const valueWithUnit = props.unit === "$k" ? `$ ${(props.value/1000).toFixed(2)} k` : `${props.value.toFixed(2)} %`

  return (
    
    <div className='w-1/4 text-foreground bg-background'>
      <Link href={`/slides`}>
        <div className='w-full text-center p-2 text-sm'>{props.title}</div>
      <div className='w-full text-center text-accent-2 p-2 text-2xl'>{valueWithUnit}</div>
       </Link>
      </div>
   
  );
};

export default React.memo(InfoCards);
