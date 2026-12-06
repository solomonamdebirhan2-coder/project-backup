from typing import Any, Optional

class Result:
    def __init__(self,success:bool , message:str, data: Optional[Any] = None):
        """
        Represents the outcome of a service operation.
        
        :parameter success: True if the operation succeeded, False otherwise.
        :parameter message: A descriptive message explaining the outcome.
        :parameter data: Optional payload (e.g., list of courses, a student object, etc.)
        """
        self.success = success
        self.message = message
        self.data = data

    def __repr__(self):
        return f"Result(success={self.success}, message='{self.message}')"