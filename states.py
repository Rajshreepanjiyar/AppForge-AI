
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional

class File(BaseModel):
    path: str = Field(description="The path to the file to be created or modified")
    purpose: str = Field(description="The purpose of the file, e.g. 'main applicaction logic', 'data processing module', etc.")

class Plan(BaseModel):
    name: str = Field(description="The name of app to be built")

    description: str = Field(
        description="A oneline description of the app to be built, e.g. 'A web application for managing person...'"
    )

    techstack: str = Field(
        description="The tech stack to be used for the app, e.g. 'python', 'javascript', 'react', 'flask', etc."
    )

    features: list[str] = Field(
        description="A list of features that the app should have, e.g. 'user authentication', 'data visualization...'"
    )

    files: list[File] = Field(
        description="A list of files to be created, each with a 'path' and 'purpose'"
    )

class ImplementationTask(BaseModel):
    filepath: str = Field(
        description="The path to the file to be modified"
    )

    task_description: str = Field(
        description="A detailed description of the task to be performed on the file to fulfill the user's requirements"
    )

class TaskPlan(BaseModel):
    implementation_steps: List[ImplementationTask] = Field(
        description="A list of steps to be taken in order to complete the implementation"
    )

    model_config = ConfigDict(extra="forbid")    

class CoderState(BaseModel):
    task_plan: TaskPlan = Field(description="The plan for the task to be implemented")

    current_step_idx: int = Field(description="The index of the current step in the implementation steps")

    current_file_content: Optional[str] = Field(
        None,
        description="The content of the file currently being edited or created."
    )    


