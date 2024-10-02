"use client";
import React, { ChangeEventHandler, useEffect, useState } from "react";
import { Ordbocker2DB } from "../api_framework/OrdbockerxStructure";

type APIProps = {};

const API: React.FunctionComponent<APIProps> = (props) => {
  const [data, setData] = useState<Ordbocker2DB>({
    profileId: "res",
    timestamp: new Date(),
    batteryEnergy: 1.0,
    batteryLife: 1.0,
    batteryCost: 1000.0,
    gridCost: 0.3,
  });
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

  const textBoxChangeHandler: ChangeEventHandler<HTMLInputElement> = async (event) => {
    const name: string = event.currentTarget.id;
    const value: string = event.currentTarget.value;
    const sendingData: Ordbocker2DB = structuredClone(data);
    switch (name) {
      case "profileId":
        sendingData.profileId = value;
        break;
      case "batteryEnergy":
        sendingData.batteryEnergy = Number(value);
        break;
      case "batteryLife":
        sendingData.batteryLife = Number(value);
        break;
      case "batteryCost":
        sendingData.batteryCost = Number(value);
        break;
      case "gridCost":
        sendingData.gridCost = Number(value);
        break;
    }
    setData(sendingData);
  };

  const POSTHandler = async () => {
    try {
      const BASE_API_URL: string = "http://127.0.0.1:3000/api/";
      (async () => {
        const responseAPI: Response = await fetch(BASE_API_URL + "compute", {
          method: "POST",
          body: JSON.stringify(data),
        });
        const body: any = await responseAPI.json();
        setPOSTResponseBody(responseAPI.ok ? JSON.stringify(body) : JSON.stringify(body.feedback));
      })();
    } catch (error) {
      console.log(error);
      setPOSTResponseBody("ERROR");
    }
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
            className="text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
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
        <p className="text-sm">Battery Life (years)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="batteryLife"
            type="text"
            value={data.batteryLife}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Battery Cost (S$/kWh)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="batteryCost"
            type="text"
            value={data.batteryCost}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <div className="flex flex-col items-start">
        <p className="text-sm">Grid Electricity Cost (S$/kWh)</p>
        <div className="w-full grid grid-rows-1 grid-cols-1">
          <input
            id="gridCost"
            type="text"
            value={data.gridCost}
            onChange={textBoxChangeHandler}
            className="uppercase text-black w-full rounded-md text-sm text-wrap p-1.5 border-2 outline-0 ring-0 ring-sky-400 border-gray-250 focus:ring-2 self-center justify-self-start"
          />
        </div>
      </div>
      <button
        id={"POSTButton"}
        type="button"
        className="bg-white text-black justify-center rounded-md min-w-20 p-2 text-sm font-semibold ring-1 ring-inset ring-myoutline shadow-sm"
        onClick={POSTHandler}
      >
        POST
      </button>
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
