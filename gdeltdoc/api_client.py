import requests
import pandas as pd

from gdeltdoc.filters import Filters

from typing import Dict, List, Optional

from gdeltdoc.helpers import load_json
from gdeltdoc.errors import InvalidQueryError, raise_response_error
from gdeltdoc._version import version

# How long to wait for the API, in seconds. This is deliberately generous because it
# often takes 15 seconds or more just to connect.
DEFAULT_TIMEOUT = 120

ARTICLE_COLUMNS = [
    "url",
    "url_mobile",
    "title",
    "seendate",
    "socialimage",
    "domain",
    "language",
    "sourcecountry",
]


class GdeltDoc:
    """
    API client for the GDELT 2.0 Doc API

    ```
    from gdeltdoc import GdeltDoc, Filters

    f = Filters(
        keyword = "climate change",
        start_date = "2020-05-10",
        end_date = "2020-05-11"
    )

    gd = GdeltDoc()

    # Search for articles matching the filters
    articles = gd.article_search(f)

    # Get a timeline of the number of articles matching the filters
    timeline = gd.timeline_search("timelinevol", f)
    ```

    ### Article List
    The article list mode of the API generates a list of news articles that match the filters.
    The client returns this as a pandas DataFrame with columns `url`, `url_mobile`, `title`,
    `seendate`, `socialimage`, `domain`, `language`, `sourcecountry`. `seendate` is a datetime in UTC.

    ### Timeline Search
    There are 5 available modes when making a timeline search:
    * `timelinevol` - a timeline of the volume of news coverage matching the filters,
        represented as a percentage of the total news articles monitored by GDELT.
    * `timelinevolraw` - similar to `timelinevol`, but has the actual number of articles
        and a total rather than a percentage
    * `timelinelang` - similar to `timelinevol` but breaks the total articles down by published language.
        Each language is returned as a separate column in the DataFrame.
    * `timelinesourcecountry` - similar to `timelinevol` but breaks the total articles down by the country
        they were published in. Each country is returned as a separate column in the DataFrame.
    * `timelinetone` - a timeline of the average tone of the news coverage matching the filters.
        See [GDELT's documentation](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
        for more information about the tone metric.
    """

    def __init__(
        self,
        max_characters_to_remove: int = 100,
        timeout: Optional[float] = DEFAULT_TIMEOUT,
    ) -> None:
        """
        Params
        ------
        max_characters_to_remove
            The API sometimes returns JSON that includes illegal characters. This is how many of
            them to remove from a response before giving up and raising a `ValueError`.

        timeout
            How long to wait for the API to connect or respond, in seconds, before raising a
            `requests.Timeout`. The API is often slow, so short timeouts are likely to fail.
            Pass `None` to wait forever.
        """
        self.max_characters_to_remove = max_characters_to_remove
        self.timeout = timeout

    def article_search(self, filters: Filters) -> pd.DataFrame:
        """
        Make a query against the `ArtList` API to return a DataFrame of news articles that
        match the supplied filters.

        Params
        ------
        filters
            A `gdelt-doc.Filters` object containing the filter parameters for this query.

        Returns
        -------
        pd.DataFrame
            A pandas DataFrame of the articles returned from the API.
        """
        articles = self._query("artlist", filters.query_string).get("articles")
        if not articles:
            formatted = pd.DataFrame(columns=ARTICLE_COLUMNS)
        else:
            formatted = pd.DataFrame(articles)

        # Don't lose all the articles if one of them has a date we can't parse
        formatted["seendate"] = pd.to_datetime(
            formatted["seendate"], format="%Y%m%dT%H%M%SZ", utc=True, errors="coerce"
        )

        return formatted

    def timeline_search(self, mode: str, filters: Filters) -> pd.DataFrame:
        """
        Make a query using one of the API's timeline modes.

        Params
        ------
        mode
            The API mode to call. Must be one of "timelinevol", "timelinevolraw",
            "timelinetone", "timelinelang", "timelinesourcecountry".

            See https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ for a
            longer description of each mode.

        filters
            A `gdelt-doc.Filters` object containing the filter parameters for this query.

        Returns
        -------
        pd.DataFrame
            A pandas DataFrame of the articles returned from the API.
        """
        timeline = self._query(mode, filters.query_string)

        # If no results
        if (timeline == {}) or (len(timeline["timeline"]) == 0):
            return pd.DataFrame()

        # Index each series by date so that pandas lines them up if their dates differ
        results = {
            series["series"]: self._to_series(series["data"], "value")
            for series in timeline["timeline"]
        }

        if mode == "timelinevolraw":
            results["All Articles"] = self._to_series(
                timeline["timeline"][0]["data"], "norm"
            )

        formatted = pd.DataFrame(results).rename_axis("datetime").reset_index()
        formatted["datetime"] = pd.to_datetime(formatted["datetime"])

        return formatted

    @staticmethod
    def _to_series(data: List[Dict], key: str) -> pd.Series:
        """
        Convert the data for one series in a timeline into a pandas Series indexed by date.
        """
        return pd.Series(
            [entry[key] for entry in data], index=[entry["date"] for entry in data]
        )

    def _query(self, mode: str, query_string: str) -> Dict:
        """
        Submit a query to the GDELT API and return the results as a parsed JSON object.

        Params
        ------
        mode
            The API mode to call. Must be one of "artlist", "timelinevol",
            "timelinevolraw", "timelinetone", "timelinelang", "timelinesourcecountry".

        query_string
            The query parameters and date range to call the API with.

        Returns
        -------
        Dict
            The parsed JSON response from the API.
        """
        if mode not in [
            "artlist",
            "timelinevol",
            "timelinevolraw",
            "timelinetone",
            "timelinelang",
            "timelinesourcecountry",
        ]:
            raise ValueError(f"Mode {mode} not in supported API modes")

        headers = {
            "User-Agent": f"GDELT DOC Python API client {version} - https://github.com/alex9smith/gdelt-doc-api"
        }

        response = requests.get(
            f"https://api.gdeltproject.org/api/v2/doc/doc?query={query_string}&mode={mode}&format=json",
            headers=headers,
            timeout=self.timeout,
        )

        raise_response_error(response=response)

        # Sometimes the API responds to an invalid request with a 200 status code
        # and a text/html content type. I can't figure out a pattern for when that happens so
        # this raises an error with the response content instead of one based on the status code.
        if "text/html" in response.headers["content-type"]:
            raise InvalidQueryError(
                f"The query was not valid. The API error message was: {response.text.strip()}"
            )

        return load_json(response.content, self.max_characters_to_remove)
