from pydantic import BaseModel, Field, model_validator
from typing import Optional, TypedDict, Annotated, Sequence, List, Union 
from config.defualt_values import SESSION_MAPPING, f1_number_to_driver_2025, f1_driver_numbers_2025
from rapidfuzz import process

class AnalysisOutput(BaseModel):
    """Schema for the structured analysis output"""
    data_car: bool = Field(description="Boolean indicating if car data is present/valid")
    data_lap: bool = Field(description="Boolean indicating if lap data is present/valid")
    analysis: bool = Field(description="Boolean indicating if analysis is complete/valid")

    

class InputToStructuredOutput(BaseModel):
    driver_name: str = Field(default=None, description="Name of the driver")
    driver_number: int = Field(default=None, description="Number of the driver")
    country: str = Field(default=None, description="Country of the event")
    session: str = Field(default=None, description="Session type (e.g., Practice, Qualifying, Race)")
    year: int = Field(default=None, description="Year of the event")
    lap_number: Optional[int] = Field(default=None, description="Lap number for telemetry data")
    speed: Optional[int] = Field(default=None, description="filter speed of the car at the given lap number")

    @model_validator(mode="after")
    def normalize_and_fill(cls, values):
        """Normalize and fill missing values in the input data"""
        driver_name = values.driver_name
        driver_number = values.driver_number
        if not driver_name and driver_number:
            complete_driver_name = f1_number_to_driver_2025[driver_number]
            values.driver_name = complete_driver_name
        if driver_name and not driver_number:
            if driver_name not in f1_driver_numbers_2025.keys():
                # Use fuzzy matching to find the closest driver name
                match, score, _ = process.extractOne(driver_name, f1_driver_numbers_2025.keys())
                
                if match and score > 70:
                    values.driver_name = match
                    values.driver_number = f1_driver_numbers_2025[match]
            else:
                values.driver_number = f1_driver_numbers_2025[values.driver_name]
        return values

    
class ClassifyQuery(BaseModel):
    f1_data_query: bool = Field(..., description="Boolean indicating if the query is related to F1 data")
    general_query: bool = Field(..., description="Boolean indicating if the query is general in nature user is not asking for any specific data")
    