







START_YEAR = 2020
BASE_MONTH = "2020-02-01"

STAGE_ORDER = ["Processing", "Freight", "Wholesale", "Retail", "Food service"]

SERIES = {
    "CES0000000001": dict(name="Total nonfarm employment", stage="Baseline",
                          kind="employment", unit="thousands", color="#666666"),
    "LNS14000000":   dict(name="Unemployment rate", stage="Baseline",
                          kind="rate", unit="percent", color="#666666"),

    # Supply Chain Employetmnet
    "CES3231100001": dict(name="Food manufacturing", stage="Processing",
                          kind="employment", unit="thousands", color="#257de0"),
    "CES4348400001": dict(name="Truck transportation", stage="Freight",
                          kind="employment", unit="thousands", color="#f47230"),
    "CES4349300001": dict(name="Warehousing and storage", stage="Freight",
                          kind="employment", unit="thousands", color="#f2a600"),
    "CES4142440001": dict(name="Grocery merchant wholesalers", stage="Wholesale",
                          kind="employment", unit="thousands", color="#00b894"),
    "CES4244500001": dict(name="Food and beverage retailers", stage="Retail",
                          kind="employment", unit="thousands", color="#6a4ce2"),
    "CES7072200001": dict(name="Food services and drinking places", stage="Food service",
                          kind="employment", unit="thousands", color="#ec4647"),
    # Food service Labor
    "CES7072200003": dict(name="Avg hourly earnings, food services", stage="Food service",
                          kind="wage", unit="dollars per hour", color="#ec4647"),
    "JTS720000000000000JOL": dict(name="Job openings, accommodation and food services",
                                  stage="Food service", kind="openings",
                                  unit="thousands", color="#ec4647"),
    # CPI
    "CUSR0000SAF11": dict(name="CPI-U: food at home (groceries)", stage="Prices",
                          kind="price", unit="index 1982-84=100", color="#257de0"),
    "CUSR0000SEFV":  dict(name="CPI-U: food away from home (restaurants)", stage="Prices",
                          kind="price", unit="index 1982-84=100", color="#f47230"),
    "CUSR0000SA0":   dict(name="CPI-U: all items", stage="Prices",
                          kind="price", unit="index 1982-84=100", color="#666666"),

    
}


# calculated series
# real wage = food service hourly earnings + overall CPI (in Febuary 2020 dollars)
REAL_WAGE_ID = "DERIVED_REAL_AHE_7220"
REAL_WAGE_META = dict(name="Real avg hourly earnings, food services (Feb 2020 dollars)",
                      stage="Food service", kind="wage", unit="Feb 2020 dollars per hour",
                      color="#ec4647")

NOMINAL_WAGE_ID = "CES7072200003" # nominal wage used for the real wage calculation
CPI_ALL_ID = "CUSR0000SA0" # overall price index used for the real wage calculation

