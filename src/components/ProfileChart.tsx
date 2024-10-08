import React, { useEffect, useState } from 'react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import { Line } from 'react-chartjs-2';
import annotationPlugin from 'chartjs-plugin-annotation';
import { useGlobalContext } from '@/context_store/global_context';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, annotationPlugin);

export function ProfileChart() {
  const { darkMode, setDarkMode } = useGlobalContext();
  const { buildingType, setBuildingType } = useGlobalContext();
  const { result, setResult } = useGlobalContext();

  useEffect(() => {
    // const labels = result.timeseries.map((timeEntry) => new Date(timeEntry.timestamp).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }));
    setData({
      labels: result.timeseries.map((timeEntry) => new Date(timeEntry.timestamp).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })),
      datasets: [
        {
          label: 'Harvested Solar Power',
          // data: Array.from(Array(24).keys()),
          data: result.timeseries.map((entry) => entry.solarPower),
          borderColor: '#facc15',
          backgroundColor: '#7c2d12',
          yAxisID: 'y',
        },
        {
          label: `${buildingType} Load Power`,
          // data: Array.from(Array(24).keys()).reverse(),
          data: result.timeseries.map((entry) => entry.loadDemand),
          borderColor: '#ef4444',
          backgroundColor: '#ffffff',
          yAxisID: 'y',
        },
      ],
    });
  }, [result, buildingType]);

  const { timeFrame, setTimeFrame } = useGlobalContext();

  const [data, setData] = useState({
    labels: result.timeseries.map((timeEntry) => new Date(timeEntry.timestamp).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })),
    datasets: [
      {
        label: 'Solar',
        // data: Array.from(Array(24).keys()),
        data: result.timeseries.map((entry) => entry.solarPower),
        borderColor: '#facc15',
        backgroundColor: '#7c2d12',
        yAxisID: 'y',
      },
      {
        label: 'Building Load',
        // data: Array.from(Array(24).keys()).reverse(),
        data: result.timeseries.map((entry) => entry.loadDemand),
        borderColor: '#ef4444',
        backgroundColor: '#ffffff',
        yAxisID: 'y',
      },
    ],
  });

  const annotation = {
    type: 'line',
    borderColor: darkMode ? 'white' : 'black',
    borderWidth: 1,
    display: (ctx: { chart: { isDatasetVisible: (arg0: number) => any } }) => ctx.chart.isDatasetVisible(1),
    label: {
      display: true,
      content: 'Now',
      position: 'start',
    },
    scaleID: 'x',
    value: result.timeseries.map((timeEntry) => new Date(timeEntry.timestamp).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })).length > timeFrame ? result.timeseries.map((timeEntry) => new Date(timeEntry.timestamp).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }))[timeFrame] : '00:00',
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
        text: 'Solar and Building Load Power Profile [MW]',
        color: 'gray',
        font: {
          size: 16,
        },
      },
      legend: {
        position: 'right' as const,
        labels: {
          usePointStyle: true,
          font: {
            size: 14,
          },
        },
      },
    },
    scales: {
      y: {
        type: 'linear' as const,
        display: true,
        position: 'left' as const,
        ticks: {
          font: {
            size: 14,
          },
        },
      },
      x: {
        ticks: {
          autoSkip: true,
          maxRotation: 90,
          // minRotation: 90,
          font: {
            size: 14,
          },
        },
      },
    },
  };

  return (
    <div className='h-full flex items-center justify-center'>
      {/* @ts-ignore */}
      <Line className='h-full' options={options} data={data} />
    </div>
  );
}
