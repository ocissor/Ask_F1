import os
import json
from urllib.parse import urlencode
import pandas as pd
from urllib.request import urlopen
from datetime import datetime, timedelta

def get_venue_details(country_name:str, session:str, year:str) -> dict:
    """
    Fetch venue details for a specific Formula 1 session using the OpenF1 API.

    This function should be the initial step when handling user queries about a specific race. 
    It retrieves structured session metadata such as circuit name, location, and timestamps 
    for a given country, session type (e.g., Race, Qualifying), and year.

    Example usage:
        If the user asks for information about the 2025 Australian Grand Prix Race, 
        then:
            country_name = "Australia"
            session = "Race"
            year = 2025

    Args:
        country_name (str): The host country of the Grand Prix (e.g., "Australia").
        session (str): The name of the session (e.g., "Race", "Qualifying", "Practice 1").
        year (int or str): The year of the event (e.g., 2025).

    Returns:
        pandas.DataFrame: A DataFrame containing venue and session details retrieved from the OpenF1 API.
    """

    params = {
        "country_name": country_name,
        "session_name": session,  # space gets encoded
        "year": year
    }

    query_string = urlencode(params)
    url = f"https://api.openf1.org/v1/sessions?{query_string}"

    response = urlopen(url)
    data = json.loads(response.read().decode('utf-8'))
    df = pd.DataFrame(data)

    return {"meeting_key":df.iloc[0]['meeting_key'], "session_key":df.iloc[0]['session_key'], "circuit_key":df.iloc[0]['circuit_key']}
    

def get_lap_data(country_name : str, session : str, year : int, driver_number : int , lap_number = None):
    """
        This tool is for getting data for a specific lap for a specific driver for a sepcific session
    """

    venue_details = get_venue_details(country_name=country_name,session=session,year=year)
    print(venue_details)
    if isinstance(lap_number, int):
        
        print(f"Getting lap data for {country_name}, {session}, {year}, driver number {driver_number}, lap number {lap_number}")
        
        params = {
            "session_key" : venue_details['session_key'],
            "driver_number" : int(driver_number),
            "lap_number" : int(lap_number)
        }

        try:
            query_string = urlencode(params)
            response_lap = urlopen(f"https://api.openf1.org/v1/laps?{query_string}")
            data_lap = json.loads(response_lap.read().decode('utf-8'))
            
            return data_lap
        
        except Exception as e:
            return e
    elif lap_number == "Fastest":
        #"lap_duration": 91.743
        print(f"Getting fastest lap data for {country_name}, {session}, {year}, driver number {driver_number}")
        
        params = {
            "session_key" : venue_details['session_key'],
            "driver_number" : int(driver_number)
        }

        try:
            query_string = urlencode(params)
            response_lap = urlopen(f"https://api.openf1.org/v1/laps?{query_string}")
            data_lap = json.loads(response_lap.read().decode('utf-8'))
            sorted_data = sorted(data_lap, key=lambda x: float('inf') if x["lap_duration"] is None else x["lap_duration"])
            return sorted_data
        
        except Exception as e:
            return e


def get_car_data(country_name, session, year, driver_number, speed=None):
    """
    Given a driver_number and a session_key, get the car_data.
    If speed is provided, filter accordingly.
    """
    print(f"Getting car data for {country_name}, {session}, {year}, driver number {driver_number}, speed {speed}")

    venue_details = get_venue_details(country_name=country_name, session=session, year=year)
    session_key = venue_details['session_key']
    print(venue_details)
    
    try:
        if speed is not None and int(speed) > 0:
            response = urlopen(f'https://api.openf1.org/v1/car_data?driver_number={int(driver_number)}&session_key={session_key}&speed>{int(speed)}')
            
        elif speed is None:
            response = urlopen(f'https://api.openf1.org/v1/car_data?driver_number={int(driver_number)}&session_key={session_key}&speed>0')
            
        data_car = json.loads(response.read().decode('utf-8'))

        return data_car

    except Exception as e:
        # Always return string-serializable errors
        return {"error": str(e), "type": e.__class__.__name__}



def analyse_telemetry(data_lap, data_car):
    """
        main tool to analyse telemetry
    """
    print("Analysing telemetry data...")

    if not data_lap or not data_car:
        return {"error": "No lap or car data provided for analysis."}
    date_start = data_lap[0]['date_start']
    lap_duration = data_lap[0]['lap_duration']

    start_dt = datetime.fromisoformat(date_start)
    end_dt = start_dt + timedelta(seconds=lap_duration)

    start_dt = start_dt.isoformat()
    end_dt = end_dt.isoformat()

    filtered_data = [
        entry for entry in data_car
        if start_dt <= entry["date"] <= end_dt
    ]

    df = pd.DataFrame(filtered_data)

    df['date'] = pd.to_datetime(df['date'],format="ISO8601")

    df = df.sort_values(by='date')
    df['speed_mps'] = df['speed'] / 3.6  # km/h ➝ m/s

    # Step 2: Compute time delta between samples (in seconds)
    df['delta_time'] = df['date'].diff().dt.total_seconds()
    df['delta_time'] = df['delta_time'].fillna(0)

    # # Step 3: Calculate distance between samples
    df['delta_distance'] = df['speed_mps'] * df['delta_time']

    # Step 4: Compute cumulative distance
    df['distance'] = df['delta_distance'].cumsum()

    return df.to_dict(orient='records')




