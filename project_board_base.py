class ProjectBoardBase:
    """Base interface for project boards and their tasks."""

    def create_board(self, request: str): raise NotImplementedError
    def close_board(self, request: str) -> str: raise NotImplementedError
    def add_task(self, request: str) -> str: raise NotImplementedError
    def update_task_status(self, request: str): raise NotImplementedError
    def list_boards(self, request: str) -> str: raise NotImplementedError
    def export_board(self, request: str) -> str: raise NotImplementedError
