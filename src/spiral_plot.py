#!/usr/bin/env python

"""Generates spiral graphs of various time series."""

from datetime import datetime
from math import isnan

import pandas as pd
import plotly.express as px
import sage.all as s
from cryptocmd import CmcScraper
from geopy.geocoders import Nominatim
from meteostat import Daily, Point
from sage.symbolic.expression import E


def _avg(lists: list[list[float]]):
    # for i in range(len(lists[0])):
    #     for j in range(len(lists)):
    #         return sum()) / len(lists)
    # return [sum([lists[j][i]
    return [sum([lists[j][i] for j in range(len(lists))]) / len(lists)
            for i in range(len(lists[0]))]


def _log(data: list[float], base: E = s.e):
    return [s.log(i, base) for i in data]


def _polar_coordinate(data: list[float], period: float, time: float,
                      optimize: bool = True):
    """Return a coordinate of the circular plot."""
    if optimize:
        radius = data[int(time)]
        if isnan(radius):
            return 0, 0
    else:
        prev = data[int(s.floor(time))]
        next = data[int(s.ceil(time))]
        diff = next - prev if next > prev else prev - next
        if isnan(diff):
            return 0, 0
        index = time - s.floor(time)
        radius = prev + index * diff if prev < next else prev - index * diff

    scalar = s.sqrt(radius**2 / 2)
    scalar = -scalar if radius < 0 else scalar
    position = ((time % period) / period) * 2 * s.pi
    return scalar, position


def _x(data: list[float], period: float, time: float):
    """Return the x-coordinate of the circular plot."""
    if time == 0:
        return 0
    scalar, position = _polar_coordinate(data, period, time)
    return scalar * s.sin(position)


def _y(data: list[float], period: float, time: float):
    """Return the y-coordinate of the circular plot."""
    if time == 0:
        return 0
    scalar, base = _polar_coordinate(data, period, time)
    return scalar * s.cos(base)


def _spiral_plot(data: dict[str, list[float]],
                 attributes: list[str],
                 plot_name: str,
                 period: float = 365.0,
                 aspectratio: float = .5,
                 log: bool = False,
                 log_base: E = s.e,
                 smoothness: int = 0,):
    """Generate a spiral plot."""
    series = _avg([data[attribute] for attribute in attributes])

    if smoothness:
        series = s.moving_average(series, smoothness)
        # for k, v in data.items():
        #     if k != "date":
        #         data[k] = s.moving_average(v, smoothness)

    if log:
        series = _log(series, log_base)

    x_axis = [_x(series, period, t) for t in range(len(series))]
    y_axis = [_y(series, period, t) for t in range(len(series))]
    z_axis = [data["date"][t] for t in range(len(series))]

    # return (x_axis, y_axis, z_axis)

    fig = px.line_3d(x=x_axis, y=y_axis, z=z_axis,)
    fig.update_scenes(aspectratio={"x": 1, "y": 1, "z": aspectratio})
    fig.write_html("plots/" + plot_name + ".html")

    return fig


def plot_weather(location: str = "London",
                 radius: int = 50_000,
                 attributes: list[str] = ["tavg"],
                 start: datetime = datetime(1678, 1, 1),
                 end: datetime = datetime(2022, 5, 5),
                 period: float = 365.0,
                 aspectratio: float = 1,
                 log: bool = False,
                 log_base: E = s.e,
                 smoothness: int = 30,
                 force_fetch: bool = False):
    """Generate spiral graphs of weather conditions in various cities."""
    if force_fetch:
        weather_data = pd.read_pickle(location + ".pkl")
        weather_data.to_pickle("data/" + location + ".pkl")
    else:
        try:
            weather_data = pd.read_pickle(location + ".pkl")
        except FileNotFoundError:
            geolocation = Nominatim(user_agent="GetLoc").geocode(location)
            geolocation = Point(geolocation.latitude,
                                geolocation.longitude,
                                geolocation.altitude)
            geolocation.radius = radius
            geolocation.max_count = 100
            geolocation.alt_range = 500
            weather_data = Daily(geolocation, start, end).fetch()
            weather_data.to_pickle("data/" + location + ".pkl")

    data = {}

    data["date"] = weather_data.index.to_list()
    data["tavg"] = weather_data["tavg"].to_list()
    data["tmin"] = weather_data["tmin"].to_list()
    data["tmax"] = weather_data["tmax"].to_list()
    data["prcp"] = weather_data["prcp"].to_list()
    data["snow"] = weather_data["snow"].to_list()
    data["wdir"] = weather_data["wdir"].to_list()
    data["wspd"] = weather_data["wspd"].to_list()
    data["wpgt"] = weather_data["wpgt"].to_list()
    data["pres"] = weather_data["pres"].to_list()

    return _spiral_plot(data, attributes, location,
                        period, aspectratio,
                        log, log_base, smoothness)


def plot_currency(currency: str = "BTC",
                  attributes: list[str] = ["low", "high"],
                  start: str = "01-01-2010",
                  end: str = "15-05-2022",
                  period: float = 365.0,
                  aspectratio: float = .5,
                  log: bool = True,
                  log_base: E = s.e,
                  smoothness: int = 0,
                  force_fetch: bool = False):
    """Generate spiral graphs of various cryptocurrencies."""
    if force_fetch:
        currency_data = CmcScraper(currency, start, end).get_dataframe()
        currency_data.to_pickle("data/" + currency + ".pkl")
    else:
        try:
            currency_data = pd.read_pickle("data/" + currency + ".pkl")
        except FileNotFoundError:
            currency_data = CmcScraper(currency, start, end).get_dataframe()
            currency_data.to_pickle("data/" + currency + ".pkl")

    data = {}

    data["date"] = currency_data["Date"].to_list()[::-1]
    data["open"] = currency_data["Open"].to_list()[::-1]
    data["high"] = currency_data["High"].to_list()[::-1]
    data["low"] = currency_data["Low"].to_list()[::-1]
    data["close"] = currency_data["Close"].to_list()[::-1]
    data["volume"] = currency_data["Volume"].to_list()[::-1]
    data["market_cap"] = currency_data["Market Cap"].to_list()[::-1]

    return _spiral_plot(data, attributes, currency,
                        period, aspectratio,
                        log, log_base, smoothness)


# g = plot_currency()
w = plot_weather()
