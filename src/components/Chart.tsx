import React from 'react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import { Line } from 'react-chartjs-2';
import annotationPlugin from 'chartjs-plugin-annotation';
import { useGlobalContext } from '@/context_store/global_context';
import { time } from 'console';
import { stringify } from 'querystring';
import { customColorClass2Hex } from '@/lib/utils';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, annotationPlugin);


export function Chart() {
  const { result, setResult } = useGlobalContext();
  const { timeFrame, setTimeFrame } = useGlobalContext();
  const { darkMode, setDarkMode } = useGlobalContext();

  const annotation = {
    type: 'line',
    borderColor: darkMode ? "white" : "black",
    borderWidth: 1,
    display: (ctx: { chart: { isDatasetVisible: (arg0: number) => any } }) => ctx.chart.isDatasetVisible(1),
    label: {
      display: true,
      content: 'Now',
      position: 'start',
    },
    scaleID: 'x',
    value: timeFrame < 10 ? '0' + String(timeFrame) : String(timeFrame),
  };

  const options = {
    responsive: true,

    interaction: {
      mode: 'index' as const,
      intersect: false,
    },
    stacked: false,
    plugins: {
      annotation: {
        annotations: {
          annotation,
        },
      },
      title: {
        display: true,
        text: 'Profile',
        color: "gray"
      },
      legend: {
        position: 'bottom' as const,
      },
    },
    scales: {
      y: {
        type: 'linear' as const,
        display: true,
        position: 'left' as const,
      },
    },
  };

  const labels = ['00', '01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '16', '17', '18', '19', '20', '21', '22', '23'];

  const data = {
    labels,
    datasets: [
      {
        label: 'Solar',
        // data: Array.from(Array(24).keys()),
        data: result.timeseries.map(entry => entry.solarPower),
        borderColor: '#facc15',
        backgroundColor: '#7c2d12',
        yAxisID: 'y',
      },
      {
        label: 'Building Load',
        // data: Array.from(Array(24).keys()).reverse(),
        data: result.timeseries.map(entry => entry.loadDemand),
        borderColor: '#ef4444',
        backgroundColor: '#ffffff',
        yAxisID: 'y',
      },
    ],
  };

  
  return (
    <div className='h-full flex items-center justify-center'>
      {/* @ts-ignore */}
      <Line className='h-full' options={options} data={data} />
    </div>
  );
}
