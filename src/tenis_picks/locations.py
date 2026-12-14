"""Ciudad de torneo (columna Location de tennis-data) -> país (código IOC) y longitud aproximada.

La longitud sirve para estimar el cambio de huso horario entre torneos (jet lag); el país,
para saber si un jugador juega en casa. Valores aproximados, hechos a mano.
"""
from __future__ import annotations

_RAW = """
Paris FRA 2.35|Melbourne AUS 144.96|New York USA -73.94|London GBR -0.13|Indian Wells USA -116.31|Miami USA -80.19
Rome ITA 12.5|Madrid ESP -3.7|Cincinnati USA -84.51|Beijing CHN 116.4|Doha QAT 51.53|Washington USA -77.04
Tokyo JPN 139.69|Eastbourne GBR 0.28|Montreal CAN -73.57|Toronto CAN -79.38|Shanghai CHN 121.47|Charleston USA -79.93
's-Hertogenbosch NED 5.3|Monte Carlo MON 7.42|Stuttgart GER 9.18|Auckland NZL 174.76|Acapulco MEX -99.82
Brisbane AUS 153.03|Barcelona ESP 2.17|Dubai UAE 55.27|Hamburg GER 9.99|Winston-Salem USA -80.24|Bastad SWE 12.85
Queens Club GBR -0.21|Moscow RUS 37.62|Sydney AUS 151.21|Birmingham GBR -1.9|Bogota COL -74.07|Gstaad SUI 7.28
Rotterdam NED 4.48|Monterrey MEX -100.31|Strasbourg FRA 7.75|St. Petersburg RUS 30.34|Vienna AUT 16.37
Delray Beach USA -80.07|Wuhan CHN 114.3|Seoul KOR 126.98|Halle GER 8.36|Adelaide AUS 138.6|Buenos Aires ARG -58.38
Hobart AUS 147.33|Basel SUI 7.59|Rio de Janeiro BRA -43.17|Istanbul TUR 28.98|Bucharest ROU 26.1|Nottingham GBR -1.15
Linz AUT 14.29|Munich GER 11.58|Guangzhou CHN 113.26|Umag CRO 13.52|Stockholm SWE 18.07|Montpellier FRA 3.88
Marseille FRA 5.37|Kitzbuhel AUT 12.39|Budapest HUN 19.04|Kuala Lumpur MAS 101.69|Metz FRA 6.18|Houston USA -95.37
Prague CZE 14.44|Newport USA -71.31|Memphis USA -90.05|Atlanta USA -84.39|Hong Kong HKG 114.17|Lyon FRA 4.84
Luxembourg LUX 6.13|Marrakech MAR -7.99|Marrakesh MAR -7.99|Chennai IND 80.27|Tashkent UZB 69.24|Palermo ITA 13.36
New Haven USA -72.93|Osaka JPN 135.5|Geneva SUI 6.14|Mallorca ESP 2.65|Rabat MAR -6.84|Quebec CAN -71.21
Sao Paulo BRA -46.63|Los Cabos MEX -109.7|Estoril POR -9.4|Antwerp BEL 4.4|Guadalajara MEX -103.35|Shenzhen CHN 114.06
Sofia BUL 23.32|Santiago CHI -70.67|San Jose USA -121.89|Belgrade SRB 20.46|Stanford USA -122.17|Nürnberg GER 11.08
Chengdu CHN 104.07|Dallas USA -96.8|Nice FRA 7.26|Tianjin CHN 117.2|Pattaya THA 100.88|Cluj-Napoca ROU 23.6
Bad Gastein AUT 13.13|Valencia ESP -0.38|Bad Homburg GER 8.62|Abu Dhabi UAE 54.37|Zagreb CRO 15.98|Berlin GER 13.4
San Diego USA -117.16|Cordoba ARG -64.18|Casablanca MAR -7.59|Singapore SGP 103.82|Nanchang CHN 115.86|Hua Hin THA 99.96
Cleveland USA -81.69|Baku AZE 49.87|Zhuhai CHN 113.58|Nur-Sultan KAZ 71.45|Brussels BEL 4.35|Pune IND 73.86
Lausanne SUI 6.63|Katowice POL 19.02|Florianopolis BRA -48.55|Austin USA -97.74|Oeiras POR -9.31|Merida MEX -89.59
Ningbo CHN 121.55|Antalya TUR 30.71|Ostrava CZE 18.29|Carlsbad USA -117.35|Quito ECU -78.47|Bangkok THA 100.5
Rouen FRA 1.1|Portoroz SLO 13.59|Monastir TUN 10.83|Fes MAR -5.0|Copenhagen DEN 12.57|Iasi ROU 27.6|Warsaw POL 21.01
Turin ITA 7.69|Parma ITA 10.33|Marbella ESP -4.88|Chicago USA -87.63|Vina del Mar CHI -71.55|Los Angeles USA -118.24
Hangzhou CHN 120.16|Almaty KAZ 76.89|Taipei TPE 121.56|Lugano SUI 8.95|Johannesburg RSA 28.05|Jiujiang CHN 116.0
Hiroshima JPN 132.46|Costa Do Sauipe BRA -38.0|Athens GRE 23.73|Zhengzhou CHN 113.63|Dusseldorf GER 6.77
Cologne GER 6.96|Tenerife ESP -16.25|Tallinn EST 24.75|Ponte Vedra Beach USA -81.39|Lexington USA -84.5
Kaohsiung TPE 120.3|Jurmala LAT 23.77|Granby CAN -72.73|Gdynia POL 18.53|Courmayeur ITA 6.97|College Park USA -76.94
Biel SUI 7.25|Riyadh KSA 46.68|Tel Aviv ISR 34.78|Sardinia ITA 9.0|Napoli ITA 14.27|Gijon ESP -5.66|Florence ITA 11.26
Cagliari ITA 9.11|Banja Luka BIH 17.19|Bali INA 115.19|Fort Worth USA -97.33|Cancun MEX -86.85
"""

LOCATIONS: dict[str, tuple[str, float]] = {}
for _item in _RAW.replace("\n", "|").split("|"):
    _item = _item.strip()
    if _item:
        _name, _ioc, _lon = _item.rsplit(" ", 2)
        LOCATIONS[_name] = (_ioc, float(_lon))


def lookup(location: object) -> tuple[str | None, float | None]:
    return LOCATIONS.get(str(location).strip(), (None, None))
