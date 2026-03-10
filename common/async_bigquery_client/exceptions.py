class AsyncBigQueryException(Exception):
    def __init__(self, exception: Exception):
        self.error_code = getattr(exception, "code", None)
        self.error_message = getattr(exception, "message", str(exception))
        self.error = exception
        super().__init__(exception)

    def __str__(self):
        return str(self.error)
