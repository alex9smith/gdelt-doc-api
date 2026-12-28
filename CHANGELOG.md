# Changelog

## Unreleased

Breaking change: rename the `json_parsing_max_depth` parameter of `GdeltDoc` to `max_characters_to_remove` (#75)
Breaking change: raise a `ValueError` when a date string isn't in YYYY-MM-DD format (#76)
Breaking change: return the `seendate` of articles as a datetime (#76)
Breaking change: include the columns when an article search has no results (#76)
Breaking change: only allow arguments to `Filters` to be passed by name (#76)
Breaking change: drop support for Python 3.10 (#76)

Add a `sort` filter to set the order of the results (#73)
Encode special characters like `&` and `#` in filters (#74)
Raise a `ValueError` when `end_date` is passed without `start_date`, or a timespan doesn't include a number (#74)
Convert datetimes with a timezone to UTC (#74)
Line up the series in a timeline by date (#74)
Add a timeout to API requests (#75)
Raise a clearer error when the API returns an empty or incomplete response (#75)
Include the API's message in errors for non-200 status codes (#77)
Raise an `InvalidQueryError` when the API rejects a query (#77)
Allow the request timeout to be changed (#77)

## 1.12.1

Fix installing from the source distribution and stop including the tests in the package (#69)
Raise a `NotImplementedError` when multiple tones are passed to a filter (#70)

## 1.12.0

Raise custom errors when the GDELT API returns a non-200 status code (#66)

## 1.11.0

Allow datetimes to be passed to `start_date` and `end_date` (#63)

## 1.10.3

Handle empty API responses in timeline search (#62)

## 1.10.2

Fix `Unpack` type hint for older Python versions (#60)

## 1.10.1

Add workaround for domain bug to filter docstring (#54)
Handle 0 results in timeline search (#55)

## 1.10.0

Add support for `tone` and `tone_absolute` filters (#51)
Fix type hints in filters (#50)

## 1.9.0

Fix JSONDecodeError when loading bad responses from the API (#47)

## 1.8.0

Add multiple nears (#31)(#45)

## 1.7.0

Add the ability to filter based on 3 letter language (#38)

## 1.6.0

Only support Python 3.10 and above (#39)
Format all files with prettier (#40)
Update package dependencies (#41)

## 1.5.0

Provide user agent in requests to the API (#22)

## 1.4.0

Validate `timespan` filter parameter to make sure it's an allowed value
Catch API errors when a query string is invalid and return them to the user

## 1.3.3

Fix a bug in `multi_repeat` which meant any filter using `OR` would fail

## 1.3.2

Fix a bug in `multi_repeat` which caused a bad response from the API which could not be parsed

## 1.3.1

Fix bug when only the first of the filter conditions (eg. keyword, near, etc.) was used

## 1.3.0

Recursively load the JSON response to remove improper characters

## 1.2.0

Add support for filtering by timespan instead of start and end date

## 1.1.0

Adds support for multiple repeat filters

## 1.0.0

First version released
