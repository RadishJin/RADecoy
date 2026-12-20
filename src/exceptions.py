class PError(Exception):
    pass

class DataError(PError):
    pass

class NotAvailError(PError):
    pass
class StericClashError(NotAvailError):
    pass