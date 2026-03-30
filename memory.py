class SessionMemory:
    def __init__(self):
        self.history = []
        self.current_profile = None
        self.last_intent = None
        self.pending_questions = []
        self.pending_request = None
        self.collected_answers = {}

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})

    def set_profile(self, profile: str):
        self.current_profile = profile

    def set_pending(self, request_data: dict, questions: list[str]):
        self.pending_request = request_data
        self.pending_questions = questions
        self.collected_answers = {}

    def clear_pending(self):
        self.pending_request = None
        self.pending_questions = []
        self.collected_answers = {}