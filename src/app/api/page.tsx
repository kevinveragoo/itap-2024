"use client";
import React, { ChangeEventHandler, useEffect, useState } from "react";
import { Ordbocker2DB } from "../api_framework/OrdbockerxStructure";

type APIProps = {};

const API: React.FunctionComponent<APIProps> = (props) => {
  const [data, setData] = useState<Ordbocker2DB>({
    profileId: "1",
    timestamp: new Date(),
    batteryEnergy: 1.0,
    costBattery: 1.0,
    costGrid: 1.0,
    evaluationYears: 10.0,
  });
  const [isChanged, setIsChanged] = useState<boolean>(false);
  const [POSTresponseBody, setPOSTResponseBody] = useState<string>("EMPTY");
  const [GETresponseBody, setGETResponseBody] = useState<string>("EMPTY");

  useEffect(() => {
    const intervalGET = setInterval(async () => {
      try {
        const timestamp = new Date();
        const BASE_API_URL: string = "http://127.0.0.1:3000/api/";
        const responseAPI: Response = await fetch(BASE_API_URL + "compute?timestamp=" + String(timestamp.getTime()), {
          method: "GET",
        });
        const body: any = await responseAPI.json();
        setGETResponseBody(responseAPI.ok ? JSON.stringify(body) : JSON.stringify(body.feedback));
      } catch (error) {
        console.log(error);
        setGETResponseBody("ERROR");
      }
    }, 5000);
    return () => clearInterval(intervalGET);
  }, []);

  useEffect(() => {
    const intervalPOST = setInterval(async () => {
      if (isChanged) {
        setIsChanged(false);
        const sendingData: Ordbocker2DB = structuredClone(data);
        sendingData.timestamp = new Date();
        try {
          const BASE_API_URL: string = "http://127.0.0.1:3000/api/";
          const responseAPI: Response = await fetch(BASE_API_URL + "compute", {
            method: "POST",
            body: JSON.stringify(sendingData),
          });
          const body: any = await responseAPI.json();
          setPOSTResponseBody(responseAPI.ok ? JSON.stringify(body) : JSON.stringify(body.feedback));
        } catch (error) {
          console.log(error);
          setPOSTResponseBody("ERROR");
        }
      }
    }, 1000);
    return () => clearInterval(intervalPOST);
  }, []);

  const textBoxChangeHandler: ChangeEventHandler<HTMLInputElement> = (event) => {
    const name: string = event.currentTarget.id;
    const value: string = event.currentTarget.value.toUpperCase();
    setData((prev) => ({ ...prev, [name]: value }));
    setIsChanged(true);
  };

  return (
    <div className="flex flex-col items-start space-y-4">
      <div className="flex flex-col items-start">
        <p className="text-sm">Profile Id</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="profileId"
            type="text"
            value={data.profileId}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Battery Energy (MWh)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="batteryEnergy"
            type="text"
            value={data.batteryEnergy}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Battery Cost (S$/kWh)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="costBattery"
            type="text"
            value={data.costBattery}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Grid Electricity Cost (S$/kWh)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="costGrid"
            type="text"
            value={data.costGrid}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Evaluation (Years)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="evaluationYears"
            type="text"
            value={data.evaluationYears}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">POST API Response</p>
        <p className="text-sm">{POSTresponseBody}</p>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">GET API Response</p>
        <p className="text-sm">{GETresponseBody}</p>
      </div>
    </div>
  );
};

export default React.memo(API);
