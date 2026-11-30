# Источники данных PlanetX и условия их использования

PlanetX не хранит и не распространяет картографические данные. Каждый
тайл показывает сервис-источник по запросу, так же как в обозревателе
QGIS. Запросы идут через сетевые настройки и дисковый кэш QGIS.
Загружается только видимая часть Земли, массового скачивания впрок
модуль не делает. Подпись источников стоит в правом нижнем углу окна
глобуса и меняется вместе с подложкой.

Условия источников сверены на их сайтах 26 сентября 2026 года. Это
изложение для ориентира, а не юридическое заключение. Обязательны
сами условия владельцев данных по ссылкам ниже.

| Источник | Что показывает | Условия | Подпись на экране |
|---|---|---|---|
| Esri World Imagery | космоснимки, подложка по умолчанию | [Esri Master License Agreement](https://www.esri.com/en-us/legal/terms/full-master-agreement) | Esri, Vantor, Earthstar Geographics, and the GIS User Community |
| OpenStreetMap | карта, подложка на выбор | [ODbL и правила использования тайлов](https://www.openstreetmap.org/copyright) | © OpenStreetMap contributors |
| OpenFreeMap | границы, реки, дороги, названия пунктов, 3D-здания | [бесплатно, в том числе коммерчески, с подписью](https://openfreemap.org/) | OpenFreeMap © OpenMapTiles, © OpenStreetMap contributors |
| Overture Maps Foundation, архив `tiles.overturemaps.org/<выпуск>/buildings.pmtiles`, выпуск - поле latest каталога `stac.overturemaps.org/catalog.json` | строка «3D-здания, Overture Maps» в каталоге «Добавить данные» | [ODbL для тем зданий](https://docs.overturemaps.org/attribution/), в теме - OpenStreetMap (ODbL), Microsoft ML Buildings, Google Open Buildings, Esri Community Maps (CC BY 4.0), сверено 25 октября 2026 года, ключ не нужен | Buildings: Overture Maps Foundation, © OpenStreetMap contributors (ODbL), Microsoft, Google Open Buildings, Esri Community Maps (CC BY 4.0) |
| [СберИндекс](https://sberindex.ru/ru/research/russian_municipal_districts_boundaries), набор в `planetx-terrain/sberindex` | границы муниципальных образований России на 1 января 2025 года | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | SberIndex - CC BY-SA 4.0 |
| AlphaEarth Foundations Satellite Embedding (Google, Google DeepMind), файлы COG `storage.googleapis.com/alphaearth_foundations/satellite_embedding/v1/annual`, указатель по зонам UTM - planetx-terrain/aef | изменения местности между двумя годами 2017-2025, строка «Изменения местности» и пункт подменю «Анализ участка» | [CC BY 4.0](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL), подпись обязательна, хранилище без учётной записи (оплату хранения несёт Google), сверено 28 октября 2026 года | AlphaEarth Foundations, Google, Google DeepMind. The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. |
| IGN LiDAR HD, слой WFS `IGNF_LIDAR-HD_METADONNEE:metadata` `data.geopf.fr/wfs`, файлы COPC `data.geopf.fr/telechargement` | облака точек лидара у точки, пункт меню на глобусе | [Licence Ouverte 2.0](https://geoservices.ign.fr/lidarhd), сверено 25 октября 2026 года, ключ не нужен, сервер отвечает 429 на частые запросы | LiDAR HD © IGN, Licence Ouverte 2.0 |
| OpenAerialMap, служба `api.openaerialmap.org/meta` и тайлы `tiles.openaerialmap.org` | окно «Снимки OpenAerialMap», снимки с дронов и самолётов в рамке вида слоями тайлов проекта | [условия OpenAerialMap](https://openaerialmap.org/legal) - доступ свободный, CC BY 4.0 с подписью contributors of Open Imagery Network, права остаются у источника снимка, при нагрузке сверх разумной просят связаться, сверено 1 ноября 2026 года. В ответе службы у снимков своя лицензия, из 300 новых 73 - CC BY-NC 4.0 и 5 - CC BY-SA 4.0, она показывается в окне и пишется в права слоя, ключ не нужен | OpenAerialMap (Open Imagery Network) и поставщик снимка |
| USGS 3DEP, коллекция `3dep-lidar-copc` STAC Microsoft Planetary Computer, файлы в Azure по ключу SAS службы без учётной записи | облака точек лидара у точки, пункт меню на глобусе | общественное достояние США, сверено 25 октября 2026 года | USGS 3DEP, public domain |
| MapLibre GL JS 5.6.0 с unpkg.com, стиль OpenFreeMap Liberty | глобус страницы «Поделиться видом», модуль библиотеку не содержит, её грузит браузер | [лицензия BSD-3-Clause](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt), стиль - условия OpenFreeMap | подпись стиля OpenFreeMap и подпись Terrain Tiles на странице |
| OSRM FOSSGIS, routing.openstreetmap.de | маршруты на машине, велосипеде и пешком, меню на глобусе | [не больше запроса в секунду, User-Agent программы, подпись и ссылка «сообщить об ошибке», без массовых запросов](https://www.fossgis.de/arbeitsgruppen/osm-server/nutzungsbedingungen/), сверено 8 октября 2026 года | © OpenStreetMap под строкой маршрута, ссылка «Ошибка на карте» |
| Copernicus Sentinel-2 L2A, файлы Element 84 на AWS | каналы и индексы слоями проекта, окно «Снимки Sentinel-2» | [правовое уведомление Copernicus](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice) - свободное воспроизведение, распространение и изменение. Изменённые данные несут подпись «Contains modified Copernicus Sentinel data [год]». Сверено 9 октября 2026 года | подпись в метаданных слоя и в окне |
| Landsat Collection 2 Level-2 и Level-1 MSS (USGS), ASTER L1T 2000-2006 (NASA, METI) и MODIS версии 061 (NASA LP DAAC, NSIDC), Microsoft Planetary Computer | снимки Landsat 4-9, Landsat 1-5 MSS, ASTER и продукты MODIS в окне снимков | данные USGS и NASA открыты, USGS и NASA просят указывать источник. Каталог и временный ключ SAS Planetary Computer - без учётной записи. Условия Planetary Computer не сверялись | подпись в метаданных слоя: «Landsat N image courtesy of the U.S. Geological Survey» или продукт MODIS с архивом NASA |
| Earth Search, Element 84 | каталог сцен Sentinel-2, STAC API `earth-search.aws.element84.com/v1` | открытый каталог [Registry of Open Data on AWS](https://registry.opendata.aws/sentinel-2-l2a-cogs/), учётная запись AWS не нужна. Сверено 9 октября 2026 года | подпись окна «Снимки Sentinel-2» |
| Mapzen Terrain Tiles | высоты рельефа | [условия по источникам высот](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | Terrain: Mapzen, SRTM, GMTED, ETOPO1 and others |
| Copernicus DEM GLO-30, файлы на AWS (copernicus-dem-30m) | высоты суши 30 м поверх Terrain Tiles с уровня 9, выбор «Уточнение суши 30 м» окна «Источники данных» | [лицензия ESA для Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) - бесплатно, у изменённых данных обязательна подпись «produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved». Коммерческое использование на странице не описано. Часть градусов в открытом наборе не выпущена, над морем файлов нет. Сверено 10 октября 2026 года | та же подпись в углу вида |
| GEDTM30 v1.2, OpenGeoHub, Ho и др., PeerJ 2025, doi:10.7717/peerj.19673 | высоты суши 30 м без леса и домов поверх Terrain Tiles с уровня 9 | [CC BY 4.0, запись Zenodo](https://zenodo.org/records/14900180), сверено 10 октября 2026 года. Авторы называют набор тестовым и дают его «как есть». Файл COG читается участками с s3.opengeohub.org | GEDTM30 v1.2: OpenGeoHub, Ho et al. 2025, CC BY 4.0 |
| ALOS World 3D-30m (AW3D30), JAXA, копия Microsoft Planetary Computer (коллекция alos-dem) | высоты суши 30 м с лесом и домами поверх Terrain Tiles с уровня 9, выбор «Уточнение суши 30 м» | [условия JAXA](https://www.eorc.jaxa.jp/ALOS/en/dataset/aw3d30/aw3d30_e.htm) - бесплатно для некоммерческих и коммерческих целей, подпись © JAXA. Ключ SAS Planetary Computer без учётной записи. Сверено 25 октября 2026 года | AW3D30 © JAXA |
| NASADEM (NASA JPL), копия Microsoft Planetary Computer (коллекция nasadem) | высоты суши 30 м между 60° ю. ш. и 60° с. ш. поверх Terrain Tiles с уровня 9 | данные NASA - общественное достояние США. Ключ SAS без учётной записи. Сверено 25 октября 2026 года | NASADEM: NASA JPL |
| USGS 3D Elevation Program 1/3″ (около 10 м), копия Microsoft Planetary Computer (коллекция 3dep-seamless, лицензия каталога PDDL-1.0) | высоты земли без леса и домов в США поверх Terrain Tiles с уровня 9 | данные USGS - общественное достояние США. Ключ SAS без учётной записи. Сверено 25 октября 2026 года | USGS 3D Elevation Program |
| GEBCO 2026 Grid, GEBCO Compilation Group, сетка 15" (около 450 м), копия COG Source Cooperative giswqs/gebco-bathymetry | глубины морей поверх Terrain Tiles с уровня 5, выбор «Глубины морей» окна «Источники данных», по умолчанию | [условия GEBCO](https://www.gebco.net/data-products/gridded-bathymetry/terms-of-use) - общественное достояние, можно копировать, изменять и использовать в коммерческих целях с подписью источника, нельзя выдавать данные за одобренные GEBCO, IHO и IOC, для навигации данные не годятся. Сверено 17 октября 2026 года. Файл COG читается участками, копию выложил Qiusheng Wu, у самого GEBCO файлы только архивом | Bathymetry: GEBCO Compilation Group (2026) GEBCO 2026 Grid |
| swissBATHY3D, swisstopo, озеро Brienzersee, производный растр | демо «Бриенцское озеро, своя батиметрия»: отметки дна 10 м, файл `planetx/demo/brienz/brienzersee_bed.tif`, собран `tools/make_bathy_demo.py` 10 октября 2026 года из сеток 1 м | [открытые данные swisstopo](https://opendata.swiss/en/dataset/swissbathy3d-bathymetrische-daten-von-schweizer-seen) - «Open use. Must provide the source», сверено 10 октября 2026 года | swisstopo swissBATHY3D, в описании меток и слоя демо |
| Mapzen Terrain Tiles, производный растр | демо «Карьер, свой рельеф»: высоты вокруг синтетического карьера, файл `planetx/demo/quarry/quarry_dem.tif`, собран `tools/make_quarry_demo.py` 5 октября 2026 года | те же условия, что у Terrain Tiles. Карьер и отвал выдуманы | подпись Terrain Tiles на экране |
| NASA GIBS, VIIRS SNPP Corrected Reflectance | облака, строка «Облака» | [данные NASA открыты, NASA просит указать источник](https://www.earthdata.nasa.gov/engage/open-data-services-software/earthdata-developer-portal/gibs-api) | NASA GIBS, VIIRS |
| NASA GIBS, MODIS Terra LST 8 дней и GHRSST MUR | температура суши и моря, строка «Температура» | [данные NASA открыты, NASA просит указать источник](https://www.earthdata.nasa.gov/engage/open-data-services-software/earthdata-developer-portal/gibs-api) | NASA GIBS, MODIS, GHRSST MUR |
| NASA SVS Deep Star Maps 2020 | Млечный путь, строка «Звёзды» | [страница SVS](https://svs.gsfc.nasa.gov/4851), SVS просит указать источник, запретов нет. Переведённая картинка лежит в выпуске `sky-2020` хранилища | NASA/Goddard SVS, Gaia DR2: ESA/Gaia/DPAC, в окне «О модуле» |
| Yale Bright Star Catalogue, 5-е издание | звёзды, строка «Звёзды» | каталог CDS V/50, условия CDS не сверены, автор принял это 29 сентября 2026 года | нет |
| OpenPlanetaryMap, Viking MDIM2.1 | снимки Марса | условия не указаны, см. раздел «Марс и Луна» | NASA, USGS, Viking MDIM2.1, OpenPlanetaryMap |
| LRO LROC WAC Global Morphology Mosaic 100 m, USGS Astrogeology | снимки Луны | данные NASA в общественном достоянии, см. раздел «Марс и Луна» | NASA, GSFC, Arizona State University, LRO LROC WAC, USGS |
| Mars MGS MOLA DEM 463 m, USGS Astrogeology | рельеф Марса | данные NASA в общественном достоянии, см. раздел «Марс и Луна» | Terrain: NASA MGS MOLA, USGS |
| Moon LRO LOLA DEM 118 m, USGS Astrogeology | рельеф Луны | данные NASA в общественном достоянии, см. раздел «Марс и Луна» | Terrain: NASA LRO LOLA, USGS |
| USGS Astrogeology, глобальные мозаики | снимки Меркурия, Венеры, спутников Юпитера и Сатурна, Цереры и Весты | общественное достояние, у части мозаик USGS просит указать авторов, см. раздел «Другие тела» | своя у каждого тела, в углу вида |
| NASA Photojournal, PIA07782 и PIA17214 | снимки Юпитера и Мимаса | изображения NASA, условия NASA для изображений, см. раздел «Другие тела» | NASA, JPL, Space Science Institute, Cassini |
| d3-celestial, Olaf Frohn | линии и названия созвездий, имена ярких звёзд, вид неба | [BSD с тремя пунктами](https://github.com/ofrohn/d3-celestial/blob/master/LICENSE), текст лицензии лежит в `planetx/data` | Constellations: d3-celestial © Olaf Frohn |
| NASA SVS Deep Star Maps 2020, карта starmap_2020_32k | «Снимки неба при приближении», поле зрения от 50° до 3° | изображение NASA SVS, [страница 4851](https://svs.gsfc.nasa.gov/4851), просят подпись NASA/Goddard SVS и Gaia DR2 ESA/Gaia/DPAC. Тайлы HiPS режет `tools/build_starmap.py`, лежат в planetx-terrain/sky/starmap. Сверено 24 октября 2026 года | Milky Way: NASA/Goddard SVS, Gaia DR2: ESA/Gaia/DPAC |
| DSS colored, HiPS службы CDS | «Снимки неба при приближении», поле зрения уже 6° | тайлы HiPS CDS (Страсбург), без ключа, в описании обзора лицензия HiPS ODbL-1.0. Сканы пластинок POSS-II, SERC и AAO принадлежат Caltech, AAO и PPARC и распространяются STScI по соглашению, [страница прав DSS](https://archive.stsci.edu/dss/copyright.html). Сверено 24 октября 2026 года. Коммерческого использования нет - модуль и PlanetX Lite свободные, исходный код на GitHub (GPL 3 и Apache 2.0), решение автора того же дня | DSS: STScI/NASA, CDS |
| OpenNGC, Mattia Verga | объекты глубокого неба - каталог `data/deepsky.json`, `tools/build_deepsky.py` | [CC BY-SA 4.0](https://github.com/mattiaverga/OpenNGC), сверено 24 октября 2026 года | в карточке объекта - «Каталог - OpenNGC, CC BY-SA 4.0» |
| USGS Spectral Library Version 7 (Kokaly и др., 2017) | эталоны окна «Минералы по спектру» - `data/spectra.json`, `tools/build_spectra.py` из архивов splib07b rsASTER, rsLandsat8 и rsSentinel2 | [ScienceBase, doi:10.5066/F7RR1WDJ](https://www.sciencebase.gov/catalog/item/586e8c88e4b0f5ce109fccae), общественное достояние США, сверено 2 ноября 2026 года | в метаданных растра угла - «USGS Spectral Library Version 7, Kokaly et al. 2017» |
| EMIT L2B MIN, NASA JPL, LP DAAC (Brodrick и др., doi:10.5067/EMIT/EMITL2BMIN.001 и .002) | окно «Минералы EMIT» - каталог NASA CMR без входа, файлы netCDF хранилища LP DAAC по ключу Earthdata | [условия NASA EOSDIS](https://www.earthdata.nasa.gov/engage/open-data-services-software-policies) - открытые данные без ограничений, просьба ссылаться на набор, сверено 2 ноября 2026 года | в правах растра - «EMIT L2B MIN, NASA JPL, LP DAAC» |
| Sesame, служба имён CDS | поиск объекта неба по имени вне каталога | [служба CDS](https://cds.unistra.fr/cgi-bin/Sesame), без ключа, запрос по Enter. Ссылка карточки ведёт в SIMBAD CDS | - |
| JPL, Approximate Positions of the Planets | положения планет на небе | [страница JPL](https://ssd.jpl.nasa.gov/planets/approx_pos.html), формулы, данные не скачиваются | Planets: JPL approximate elements |
| Астрономический альманах, формулы малой точности | положение Луны на небе | формулы, данные не скачиваются | нет |
| Каталог старых карт сайта «Это Место», https://etomesto.com/ | окно «Старые карты «Это Место»» - год, название и ссылка на страницу карты | список карт у точки - служебная страница сайта `listmap.php` по широте и долготе, без ключа, один запрос на действие пользователя. Отдельных правил на сайте 13 октября 2026 года не найдено, файлы карт сайт даёт «для персонального некоммерческого использования». Тайлы и файлы карт модуль не запрашивает, тайлы закрыты ключом сеанса. Решение автора того же дня - каталогом, владельцы сайта при желании выходят на автора | Это Место, etomesto.com |
| Геоид EGM2008, NGA, 2008, в сетке 5' набора GeographicLib egm2008-5.pgm (Charles Karney) | строка «Геоид» | модель NGA - данные правительства США. Сетка GeographicLib скачана с SourceForge 13 октября 2026 года, условия набора GeographicLib отдельно не сверялись. `tools/build_geoid.py` режет её в тайлы Terrarium уровней 0-4 в planetx-terrain/geoid, 341 файл, 18 МБ | EGM2008, NGA |
| Магнитные аномалии EMAG2v3, NOAA NCEI и CIRES, 2017, https://www.ncei.noaa.gov/products/earth-magnetic-model-anomaly-grid-2 | строка «Магнитные аномалии», значение в окне «Объекты» | данные NOAA - общественное достояние США. Сетка на высоте 4 км (EMAG2_V3_UpCont_DataTiff.tif, 240 МБ, скачана 13 октября 2026 года) нарезана `tools/build_emag.py` в тайлы значений уровней 0-5 в planetx-terrain/emag, 1365 файлов, 51 МБ | EMAG2v3, NOAA NCEI |
| Магнитные полюса NOAA NCEI, Wandering of the Geomagnetic Poles (модели gufm1 и IGRF), и коэффициенты IGRF-14, IAGA 2024 | строка «Магнитные полюса», поле в окне «Объекты» | данные NOAA - общественное достояние США, коэффициенты IGRF IAGA публикует свободно. Таблицы полюсов 1590-2025 годов - файл модуля `data/magnetic_poles.json` (`tools/build_poles.py`), коэффициенты - `data/igrf14coeffs.txt` как есть, скачаны 13 октября 2026 года | NOAA NCEI, IGRF-14 IAGA |
| Модель поля gufm1, Jackson, Jonkers, Walker 2000, https://geomag.colorado.edu/node/669 | поле 1590-1899 годов в окне «Объекты», строка «Линии склонения» | лицензии у файла нет, сайт выкладывает его с разрешения автора модели. Модуль файл не распространяет, а скачивает в профиль QGIS при первом обращении к году до 1900 | gufm1, Jackson et al. 2000 |
| Скорости плит NNR-MORVEL56, Argus, Gordon, DeMets 2011, doi:10.1029/2011GC003751, и контуры плит PB2002 (Bird 2003, Nordpil, ODC Attribution 1.0) | строка «Скорости плит» | таблица полюсов статьи не охраняется авторским правом США («not subject to U.S. copyright»). Растр плит 0.25° с полюсами - файл модуля `data/plate_motion.json` (`tools/build_plate_motion.py`), 14 КБ | NNR-MORVEL56, PB2002 |
| Вулканы голоцена, Smithsonian Global Volcanism Program, Volcanoes of the World, https://volcano.si.edu/ | строка «Вулканы» | общие условия Smithsonian разрешают некоммерческое использование. Модуль список не распространяет, а скачивает запросом WFS при первом включении в профиль QGIS, около 2 МБ | Global Volcanism Program, Smithsonian Institution |
| Возраст океанической коры, Seton и соавторы 2020, EarthByte, https://www.earthbyte.org/ | строка «Возраст океанического дна» | CC BY 4.0. Сетка 6' нарезана `tools/build_field.py` в тайлы значений уровней 0-5 в planetx-terrain/seafloor_age, 743 файла, 7.9 МБ | Seton et al. 2020, EarthByte, CC BY 4.0 |
| Тепловой поток, сетка кригинга базы IHFC Global Heat Flow Database 2024, Petrunin и соавторы 2026, doi:10.5880/gfz.khag.2026.004 | строка «Тепловой поток» | CC BY 4.0. Сетка 0.5° пересчитана на середины клеток и нарезана `tools/build_field.py` в тайлы уровней 0-3 в planetx-terrain/heatflow, 85 файлов, 3.1 МБ | IHFC 2024, CC BY 4.0 |
| Модель гравитационного поля XGM2019e_2159, Zingerle и соавторы 2020, ICGEM, doi:10.5880/ICGEM.2019.007 | строка «Аномалии силы тяжести» | CC BY 4.0. Аномалия в свободном воздухе до степени 719 на сетке 0.25° считается `tools/build_gravity.py`, тайлы уровней 0-5 в planetx-terrain/gravity, 1365 файлов, 41.5 МБ. Сетка WGM2012 BGI не взята, её условия запрещают передачу | XGM2019e, Zingerle et al. 2020, CC BY 4.0 |
| Рельеф ETOPO 2022, шаг 60", NOAA NCEI, doi:10.25921/fd45-gt74 | строка «Аномалии Буге» | Общественное достояние США. Отметки коренного рельефа с дном морей и верха льда, по ним `tools/build_bouguer.py` считает простую поправку Буге и поправку на рельеф вокруг к аномалии в свободном воздухе XGM2019e, сетка 0.25°, тайлы уровней 0-5 в planetx-terrain/bouguer, 1365 файлов, 56 МБ. Сам рельеф модуль не несёт | XGM2019e, Zingerle et al. 2020, CC BY 4.0; relief: ETOPO 2022, NOAA NCEI |
| Томография мантии SEISGLOB2, Durand и соавторы 2017, каталог EarthScope EMC, doi:10.17611/DP/EMCSEISGLOB2 | пункт «Томография мантии» строки «Разрез Земли» | лицензии нет, каталог просит ссылаться на статью. Модуль модель не распространяет, а скачивает файл netCDF около 28 МБ при первом включении, итог - файл профиля QGIS | SEISGLOB2, Durand et al. 2017, EarthScope EMC |
| Границы плит PB2002, Bird 2003, G-cubed 4(3), 1027; в GIS - Hugo Ahlenius, Nordpil | границы литосферных плит, строка «Границы плит» | [Open Data Commons Attribution 1.0](https://github.com/fraxen/tectonicplates), авторы просят указывать Hugo Ahlenius, Nordpil и Peter Bird. Шаги границ склеены в 1679 линий в файле модуля `data/plates.json`, сверено 4 октября 2026 года | Plate boundaries: Bird 2003, PB2002, Hugo Ahlenius, Nordpil |
| GEM Global Active Faults, Styron и Pagani 2020, Earthquake Spectra 36(1_suppl), doi:10.1177/8755293020944182 | строка «Активные разломы» витрины, 13 696 линий | [CC BY-SA 4.0](https://github.com/GEMScienceTools/gem-global-active-faults), сверено 17 октября 2026 года. Файл gem_active_faults_harmonized.geojson около 10.6 МБ скачивается с GitHub при первом включении и лежит в профиле QGIS, модуль его не передаёт | Active faults: GEM Global Active Faults, Styron and Pagani 2020, CC BY-SA 4.0 |
| Macrostrat, Peters и соавторы, университет Висконсин-Мэдисон, https://macrostrat.org/ | строка «Геологическая карта» витрины, тайлы `tiles.macrostrat.org/carto` и сведения о породе в точке `api/v2/mobile/map_query` | все данные - CC BY 4.0 по ответу `/api/v2/meta`, сверено 17 октября 2026 года, ключ не нужен. Macrostrat просит ссылаться на платформу, первичные карты перечислены у него в `/defs/sources`. Тайлы идут через кэш QGIS, сведения запрашиваются по одному на щелчок | Geology: Macrostrat, CC BY 4.0 |
| GLiM, Global Lithological Map Database v1.0, Hartmann и Moosdorf 2012, G3 13, Q12004, doi:10.1029/2012GC004370 | строка «Литология» витрины, 16 классов пород | запись [PANGAEA 788537](https://doi.org/10.1594/PANGAEA.788537) под CC BY 3.0. Полная база LiMW_GIS 2015 (1.1 ГБ) скачана 17 октября 2026 года по ссылке этой записи, отдельной лицензии у архива нет. `tools/build_glim.py` растрирует классы с клеткой 1 км и режет тайлы PNG уровней 0-7 в planetx-terrain/glim | Lithology: GLiM, Hartmann & Moosdorf 2012, CC BY 3.0 |
| ESA WorldCover 2021 v200, Zanaga и соавторы 2022, doi:10.5281/zenodo.7254221, мозаика Microsoft Planetary Computer | строка «Покрытие земель» витрины, 11 классов, пиксель 10 м | [CC BY 4.0](https://esa-worldcover.org/en/data-access), просьба ESA - подпись «ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium». Раскрашенные тайлы - служба данных Planetary Computer с уровня 6, служба тайлов Terrascope 17 октября 2026 года обрывала соединение. Уровни 0-5 собраны `tools/build_worldcover.py` из тайлов уровня 6 и лежат в planetx-terrain/worldcover. Условия Planetary Computer не сверялись | Land cover: ESA WorldCover 2021, CC BY 4.0 |
| Fields of the World, набор ftw/global-data, Taylor Geospatial Institute и соавторы, Robinson и соавторы 2026, arXiv:2605.11055 | строки «Границы полей 2025» и «Границы полей 2024» витрины, архивы PMTiles на Source Cooperative читаются частями с уровня 10 | CC-BY-4.0 по странице набора и его каталогу STAC, сверено 1 ноября 2026 года, ключ не нужен. Поля - оценка модели PRUE по снимкам Sentinel-2, не кадастр. Оценка - `confidence_mean` / 0.578178, показ от 69 по рекомендации набора. Тайлы идут мимо дискового кэша, модуль их не хранит | Fields of the World, CC BY 4.0 |
| JRC Global Surface Water 1984-2021, Pekel и соавторы 2016, Nature 540, 418-422 | строки «Повторяемость воды» и «Изменения воды» витрины, тайлы `storage.googleapis.com/global-surface-water/tiles2021` до уровня 13 | [«produced under the Copernicus Programme and is provided free of charge, without restriction of use»](https://global-surface-water.appspot.com/download), сверено 17 октября 2026 года. Набор 1984-2024 на странице есть, его тайлов в хранилище нет. Тайлы идут через кэш QGIS, модуль их не хранит | Surface water: EC JRC/Google, Pekel et al. 2016 |
| SoilGrids 2.0, ISRIC - World Soil Information, Poggio и соавторы 2021, doi:10.5194/soil-7-217-2021 | строки «Глина в почве», «Песок в почве», «Органический углерод почвы», «Кислотность почвы» группы «Почвы» витрины, слой 0-5 см, среднее | [CC BY 4.0](https://www.isric.org/explore/soilgrids), сверено 17 октября 2026 года. Картинки - WMS maps.isric.org, значение в точке - запрос GetFeatureInfo на щелчок, REST API SoilGrids в тот день отвечал 503. Модуль данные не хранит | Soil: SoilGrids 2.0, ISRIC, CC BY 4.0 |
| ISC-GEM Global Instrumental Earthquake Catalogue, International Seismological Centre и GEM Foundation, doi:10.31905/d808b825, через ComCat USGS (catalog=iscgem) | строка «Исторические землетрясения» витрины, 74 153 события 1904-2024 годов | [CC BY-SA 3.0](http://www.isc.ac.uk/iscgem/download.php), сверено 17 октября 2026 года. Сайт ISC отдаёт файл после анкеты с именем и почтой, поэтому каталог берётся у ComCat запросами по промежуткам лет, около 13 МБ CSV при первом включении, итог - файл профиля QGIS, модуль его не передаёт | Historical earthquakes: ISC-GEM, ISC and GEM Foundation, CC BY-SA 3.0 |
| USGS, сводка землетрясений M4.5+ за 30 суток | землетрясения, строка «Землетрясения» | [данные USGS в общественном достоянии США, USGS просит указать источник](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits), сверено 2 октября 2026 года | Earthquakes: USGS |
| PREM, Dziewonski, Anderson, 1981 | радиусы оболочек, строка «Разрез Земли» | опубликованная модель, радиусы границ записаны в код, данные не скачиваются | PREM, в шкале оболочек |
| CRUST1.0, Laske, Masters, Ma, Pasyanos, 2013 | слои коры на гранях, строка «Разрез Земли» | [страница модели](https://igppweb.ucsd.edu/~gabi/crust1.html), лицензии нет, авторы просят ссылку на сайт или статью EGU2013-2658. Модуль не распространяет модель, а скачивает архив с сайта UCSD при первом показе, сверено 2 октября 2026 года | CRUST1.0, Laske, Masters, Ma, Pasyanos |
| USGS Slab2, Hayes, 2018, doi:10.5066/F7PV6JNV | плиты на гранях разреза Земли | [данные USGS в общественном достоянии США](https://www.usgs.gov/data/slab2-a-comprehensive-subduction-zone-geometry-model), USGS просит ссылку. Условие выпуска - вне контура зоны модель не применять, узлы вне контура удалены. Сетки глубины, толщины и падения прорежены до 0.1° и лежат файлами зон в хранилище planetx-terrain, папка `slab2`, сверено 2 октября 2026 года | Slabs: USGS Slab2 |
| PALEOMAP PaleoDEM, Scotese & Wright 2018, doi:10.5281/zenodo.5460860 | рельеф суши и глубины моря в прошлом, строка «Палеогеография» | [Creative Commons Attribution 4.0](https://zenodo.org/records/5460860), сверено 5 октября 2026 года. Источник выбрал автор 5 октября 2026 года вместо масок суши модели Merdith et al. 2021 из веб-службы GPlates. Сетки 0.1° на 109 возрастов 0-540 млн лет раскрашены по высоте с отмывкой и лежат тайлами в planetx-terrain, папка `paleo/paleomap` | Paleogeography: PALEOMAP PaleoDEM, Scotese & Wright 2018, CC BY 4.0 |
| NASA GIBS, 23 слоя тем: OMPS, MODIS, AIRS, MERRA-2, IMERG, SMAP, GHRSST MUR, PACE, TROPOMI, OMI, OCO-2, VIIRS | группы тем «Планета огня», «Планета воды», «Планета воздуха», «Земля и жизнь» | [открытые данные NASA, GIBS просит указывать источник](https://nasa-gibs.github.io/gibs-api-docs/), сверено 5 октября 2026 года. Условия отдельных наборов, например TROPOMI программы Copernicus, не сверялись. Тайлы запрашиваются у GIBS по дням ряда, модуль их не хранит | NASA GIBS |
| OpenStreetMap, тоннели Vegas Loop | демо «Тоннели Vegas Loop»: трассы тоннелей The Boring Company и станции, файл `planetx/demo/vegas`, собран `tools/make_tunnel_demo.py` 4 октября 2026 года | [ODbL](https://www.openstreetmap.org/copyright), файл демо - производная база данных под ODbL. Глубина 12 м - допущение по открытым сведениям, в OpenStreetMap её нет | © OpenStreetMap contributors, в описании меток демо |
| NASA GIBS WMS, MODIS Terra Corrected Reflectance True Color | демо «Аральское море»: снимки 24 августа 2000, 25 августа 2014 и 4 сентября 2023 года | [открытые данные NASA, GIBS просит указывать источник](https://nasa-gibs.github.io/gibs-api-docs/), сверено 5 октября 2026 года. В демо лежат ссылки на запрос GetMap, картинки модуль не хранит | NASA GIBS, в описании картинок демо |
| Wikimedia Commons, «Moynaq, Aral Lake, Ship Wrecks, Uzbekistan.jpg», автор THORSTEN | демо «Аральское море», фото у Муйнака | [CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:Moynaq,_Aral_Lake,_Ship_Wrecks,_Uzbekistan.jpg), сверено 5 октября 2026 года. В демо лежит ссылка на файл | THORSTEN, CC BY-SA 4.0, в описании фото |
| Wikimedia Commons, «Aral map.png», автор Kmusser | демо «Аральское море», карта бассейна на экране | [CC BY-SA 2.5](https://commons.wikimedia.org/wiki/File:Aral_map.png), сверено 5 октября 2026 года. В демо лежит ссылка на файл | Kmusser, CC BY-SA 2.5, в описании карты |
| NASA Black Marble 2016, VIIRS_Night_Lights в NASA GIBS | огни городов на ночной стороне при строке «Солнце» | [открытые данные NASA, GIBS просит указывать источник](https://nasa-gibs.github.io/gibs-api-docs/), сверено 5 октября 2026 года. Тайлы уровней 0-8 запрашиваются у GIBS через кэш QGIS, модуль их не хранит | NASA Black Marble |
| NASA FIRMS, VIIRS NOAA-20, сводка за 24 часа | строка «Пожары» группы «Планета огня» | [открытые данные NASA](https://www.earthdata.nasa.gov/data/tools/firms), сверено 5 октября 2026 года, источник выбрал автор в тот же день. При передаче данных третьим лицам NASA просит указать FIRMS, LANCE и ESDIS, данные даются «как есть». Сводка CSV скачивается при включении строки, модуль её не хранит и не передаёт | Fires: NASA FIRMS VIIRS NOAA-20 |
| NOAA GFS 0.25°, файлы GRIB2 на AWS (noaa-gfs-bdp-pds), зеркала Google Cloud (global-forecast-system) и Azure (noaagfs) с 11 октября 2026 года | группа «Погода» раздела «Слои» | [открытые данные NOAA, «can be used as desired»](https://registry.opendata.aws/noaa-gfs-bdp-pds/), сверено 6 октября 2026 года. NOAA просит указывать источник и не выдавать изменённые данные за исходные. Поле берётся участком файла по индексу .idx, сервер NOMADS не используется - он просит 10 с между запросами фильтра | NOAA GFS |
| NOAA SWPC, прогноз полярного сияния OVATION, файл ovation_aurora_latest.json | карта «Полярное сияние» группы «Погода» витрины | данные службы космической погоды NOAA - общественное достояние США, NOAA просит указывать источник. Страница продукта 12 октября 2026 года из среды помощника не открылась, условия на ней не сверены. Файл скачивается при включении карты не чаще раза в 10 минут, модуль его не хранит и не передаёт | NOAA SWPC OVATION |
| CelesTrak, орбитальные элементы GP в CSV по группам | строка «Спутники» раздела «Слои» | [правила использования CelesTrak](https://celestrak.org/usage-policy.php), сверены 6 октября 2026 года, источник выбрал автор в тот же день. Группа скачивается не чаще одного обновления, данные обновляются раз в 2 часа, после ответа с ошибкой запросы прекращаются. Требований к подписи и передаче данных в правилах нет. Группа хранится файлом в профиле QGIS, модуль её не передаёт | Satellites: CelesTrak |
| Fintraffic Digitraffic, положения поездов train-locations/latest и виды поездов GraphQL currentlyRunningTrains | строка «Поезда Финляндии» категории «Транспорт» каталога, демо «Поезда Финляндии, вживую» | [CC BY 4.0](https://www.digitraffic.fi/en/railway-traffic/), [правила запросов](https://www.digitraffic.fi/en/support/instructions/) - заголовок Digitraffic-User без личных данных (модуль шлёт «PlanetX»), сжатие ответа обязательно, без заголовка не больше 60 запросов в минуту с адреса, сверено 18 октября 2026 года. Положения просятся раз в 10 с, виды - раз в 5 минут, модуль их не хранит и не передаёт. Рельсы для хода поездов - тайлы векторной основы OpenFreeMap (OpenStreetMap, ODbL) | Trains: Fintraffic / digitraffic.fi, CC BY 4.0 |
| Fintraffic Digitraffic, AIS судов ais/v1/locations и ais/v1/vessels | строка «Суда Балтики» категории «Транспорт» | [CC BY 4.0, коммерческое использование разрешено](https://www.digitraffic.fi/en/terms-of-service/), заголовок Digitraffic-User «PlanetX», сжатие обязательно, сверено 19 октября 2026 года. Положения раз в 20 с, сведения о судах раз в 10 минут, модуль их не хранит и не передаёт. Охват - Финский и Ботнический заливы, Балтика у Финляндии | Ships: Fintraffic / digitraffic.fi, CC BY 4.0 |
| adsb.lol, ADS-B самолётов v2/point в круге у точки взгляда | строка «Самолёты» категории «Транспорт» | без ключа, [условия сайта](https://www.adsb.lol/privacy-license/) - CC0 на данные фидеров, лицензия выдачи API не названа, ключ обещан в будущем, сверено 19 октября 2026 года. Запрос о лицензии выдачи автор отправил 19 октября 2026 года (`site/letter_adsblol.md`). Flightradar24 (API только платный) и MarineTraffic (условия Kpler запрещают снимать данные и коммерческое использование) не взяты. adsb.fi, airplanes.live и OpenSky - только некоммерческое использование | Aircraft: adsb.lol |
| USGS MRDS (Mineral Resources Data System), Major mineral deposits of the world, USGS OFR 2005-1294, и Mineral operations outside the United States (minfac) | строка «Месторождения» витрины, около 314 тысяч точек, из них 6478 рудников и заводов мира, набор minfac добавлен 11 октября 2026 года | данные USGS в общественном достоянии США, [USGS просит указать источник](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits). На страницах [MRDS](https://mrdata.usgs.gov/mrds/) и [крупных месторождений](https://mrdata.usgs.gov/major-deposits/) своей лицензии нет, сверено 10 октября 2026 года. Архивы скачиваются при первом включении, разобранные массивы лежат файлом в профиле QGIS, модуль их не передаёт | Deposits: USGS MRDS, USGS OFR 2005-1294 |
| Wikimedia Commons и Wikimaps Warper, карты Москвы 1813, 1860, 1900, 1917 и 1935 годов | демо «Москва, исторические карты» | файлы Commons «Plan of Moscow 1813.jpg», «Moscow 1860 - Shubert map.jpg», «Moscow suburbs 1900.jpg», «Plan of Moscow 1917.jpg», «Moscow General plan 1935.jpg» в общественном достоянии, сверено 10 октября 2026 года. Привязку сделали участники [Wikimaps Warper](https://warper.wmflabs.org/), тайлы XYZ приходят с его сервера, модуль их не хранит. У плана 1912 года тайлы есть только с уровня 14, он в демо не вошёл | Wikimedia Commons, Wikimaps Warper, в описании меток демо |
| 3D-модели автора модуля, Valery35, 3D Warehouse - Зачатьевская церковь в Суздале и церковь Покрова Пресвятой Богородицы в Перми | демо «3D-модели, Суздаль и Пермь», файл `planetx/demo/models.planetx`, собран `tools/make_demo.py` 13 октября 2026 года из KMZ Google Earth Pro | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), решение автора от 13 октября 2026 года | Valery35, 3D Warehouse, CC BY 4.0, в описании моделей демо |
| Global-scale mining polygons, версия 2, Maus и соавторы, 2022, doi:10.1594/PANGAEA.942325 | строка «Горные разработки» витрины, 44 929 контуров горных разработок по снимкам Sentinel-2 2019 года | [CC BY-SA 4.0](https://doi.org/10.1594/PANGAEA.942325), сверено 11 октября 2026 года. Файл GeoPackage 24.7 МБ скачивается при первом включении и лежит в профиле QGIS, модуль его не передаёт | Mining areas: Maus et al. 2022, CC BY-SA 4.0 |
| OpenStreetMap через Overpass API (overpass-api.de, зеркала overpass.kumi.systems и overpass.private.coffee) | строки «Шахты и карьеры OSM» (man_made=mine и mineshaft, landuse=quarry, industrial=mine) и «ЛЭП, кабели и трубопроводы OSM» (power=line, power=cable, power=substation, communication=line, man_made=pipeline), у вида | [ODbL](https://www.openstreetmap.org/copyright), [правила Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances) - разумная частота, свой User-Agent. Один запрос на участок вида, к одному серверу не чаще раза в 2 с, после отказа сервер ждёт паузу от 30 с, запрос идёт на другое зеркало, сверено 11 октября 2026 года | Mines: © OpenStreetMap contributors |
| OpenStreetMap, подводные кабели (communication=line и power=cable под водой), выборка Overpass 11 октября 2026 года | строка «Подводные кабели» группы «Карта», файл модуля `data/cables.json` | [ODbL](https://www.openstreetmap.org/copyright), файл - производная база под ODbL, собирает `tools/build_cables.py`. Карта TeleGeography не взята - под CC BY-SA 4.0 у неё только изображения карт, геометрия кабелей - платная подписка, [условия](https://www2.telegeography.com/license-telegeography-map) сверены 11 октября 2026 года | Submarine cables: © OpenStreetMap contributors |
| NOAA CoastWatch, ERDDAP nesdisSSH1day - геострофические течения ugos, vgos по спутниковой альтиметрии, сутки, 0.25° | строка «Течения» витрины, выборка через 0.5° за последние сутки | «The data may be used and redistributed for free but is not intended for legal use» ([описание набора](https://coastwatch.pfeg.noaa.gov/erddap/info/nesdisSSH1day/index.html)), сверено 11 октября 2026 года. Файл netCDF около 4 МБ скачивается при включении раз за сеанс, модуль его не хранит | Currents: NOAA CoastWatch, NESDIS SSH |
| David Rumsey Map Collection: изображения IIIF (images.iiifhosting.com) и каталог Стэнфорда «Georeferenced Maps Metadata» (purl.stanford.edu/ss311gz1992) | окно «Карты Рамсея» меню на глобусе, каталог - planetx-terrain/rumsey | каталог - [CC0](https://purl.stanford.edu/ss311gz1992), изображения - CC BY-NC-SA 3.0 по [записи Стэнфорда](https://purl.stanford.edu/xh235dd9059), сверено 11 октября 2026 года, условия на davidrumsey.com не сверены. Модуль изображения не хранит и не передаёт, карту собирает и привязывает пользователь у себя, в окне и в метаданных слоя - некоммерческое использование. Коммерческое использование - через rumseymapcenter@stanford.edu | Historical maps: David Rumsey Map Collection, CC BY-NC-SA 3.0 |
| WRI Global Power Plant Database, версия 1.3.0 | строка «Электростанции» витрины, 34 936 электростанций | [CC BY 4.0](https://datasets.wri.org/dataset/globalpowerplantdatabase), сверено 11 октября 2026 года. Архив около 4 МБ скачивается при первом включении, разобранные массивы лежат файлом в профиле QGIS, модуль их не передаёт. Данные на 2021 год, у части станций место указано неверно | Power plants: WRI Global Power Plant Database, CC BY 4.0 |
| Vantor Open Data (прежде Maxar Open Data), каталог STAC `vantor-opendata.s3.amazonaws.com/events/catalog.json` | карта «Снимки событий» группы «Архив снимков», окно «Снимки событий» | CC BY-NC 4.0 в каталоге и у каждого снимка, сверено 25 октября 2026 года, ключ не нужен. См. раздел «Снимки событий Vantor и Planet» | Vantor Open Data, CC BY-NC 4.0 |
| Planet Disaster Data, Planet Labs PBC, Source Cooperative, каталог STAC `data.source.coop/planet/disasterdata/catalog.json` | карта «Снимки событий» группы «Архив снимков», окно «Снимки событий» | CC BY-NC 4.0, © Planet Labs PBC, сверено 25 октября 2026 года, ключ не нужен. См. раздел «Снимки событий Vantor и Planet» | Planet Labs PBC, CC BY-NC 4.0 |
| Nominatim | поиск места по названию | [правила использования Nominatim](https://operations.osmfoundation.org/policies/nominatim/) | © OpenStreetMap contributors, в окне «О модуле» |

## Nominatim - поиск места

Поле «Поиск» отправляет название места в Nominatim, геокодер
OpenStreetMap. Правила сервиса соблюдаются в коде. Запрос уходит только
по Enter или кнопке «Поиск», подсказок по мере ввода нет. Запросы идут
не чаще одного в секунду. Заголовок `User-Agent` называет PlanetX
и адрес хранилища. Ответы запоминаются до закрытия окна, повторный поиск
того же слова в сеть не ходит. Координаты в поле разбираются без сети.

## Esri World Imagery - пример подложки

Esri World Imagery стоит в PlanetX подложкой по умолчанию как пример.
В свойствах вида она так и названа, «Esri World Imagery - пример».
Вместо неё можно выбрать OpenStreetMap или любое своё подключение XYZ
Tiles из обозревателя QGIS.

В описании слоя в ArcGIS Online сказано, что слой лицензирован
по Esri Master License Agreement. Для показа слоя в сторонней
программе важны такие пункты соглашения в редакции от 1 августа
2025 года:

- Данные разрешено показывать и включать в отчёты с подписью Esri
  и её поставщиков как источника, пункт 3.2 b.
- Данные разрешено использовать с продуктами, для которых их
  предоставила Esri. Иное использование требует письменного
  разрешения, пункт 3.2 a. Использовать данные в неразрешённом
  сервисе или продукте нельзя, пункт 3.3 a.
- Скачивать и хранить данные нельзя, кроме пакетов Esri для работы
  без сети, пункт 3.2 c. В описании слоя отдельно сказано, что он
  не предназначен для выгрузки тайлов для работы без сети.

Прямого разрешения показывать World Imagery в программах не от Esri
соглашение не содержит. Прямого запрета именно на такой показ в нём
тоже нет. PlanetX показывает слой с подписью, без массового
скачивания и без выгрузки для работы без сети. Кому нужна
определённость, особенно в коммерческой работе, сверяет условия
с Esri или выбирает в свойствах вида другую подложку.

Окна «Классификация» и «Похожие области» с источником «Подложка глобуса»
собирают тайлы текущей подложки под участком в картинку в памяти, на диск
она не пишется, запись в проект - классы и объекты с подписью источника.
Пункт 3.2 a соглашения Esri разрешает данные только с продуктами, для
которых их предоставила Esri, поэтому прямого разрешения на такой расчёт
нет. У Google и Bing условия запрещают доступ по прямому адресу тайлов.
Перед первым расчётом по каждой подложке окно предупреждает об этом,
решение и ответственность - за пользователем.

## Esri Arctic Imagery и Antarctic Imagery - полярные шапки

Выше 85.05° сетка Web Mercator кончается. При подложке из снимков
шапки выше этой широты закрываются снимками служб Esri
`Polar/Arctic_Imagery` (EPSG:5936) и `Polar/Antarctic_Imagery`
(EPSG:3031) на `server.arcgisonline.com`, по 36 тайлов уровня 8 на
полюс. Это решение автора от 23 октября 2026 года. Подпись службы - «Source:
Earthstar Geographics», сверено 23 октября 2026 года. Условия - Esri
Master License Agreement, как у World Imagery. На снимке подпись
«Earthstar Geographics, Esri» стоит, если подпись подложки её не
содержит.

## Esri World Imagery Wayback - архив снимков

Тема «Esri Wayback» группы «Архив снимков» показывает прежние выпуски
той же подложки Esri World Imagery, 197 выпусков с 20 февраля 2014 года
на 18 октября 2026 года. Список выпусков - открытый файл
`waybackconfig.json`, тайлы - служба `wayback.maptiles.arcgis.com`,
сведения о снимке - службы `World_Imagery_Metadata` того же выпуска.

Описание слоя выпуска в ArcGIS Online сверено 18 октября 2026 года.
Слой лицензирован по Esri Master License Agreement, как World Imagery,
и не предназначен для выгрузки тайлов для работы без сети. Подпись
источника - «Esri, Vantor, Earthstar Geographics, and the GIS User
Community». Разбор пунктов соглашения - в разделе об Esri World
Imagery выше, он относится и к архиву. «В проект QGIS…» добавляет
выпуск слоем тайлов XYZ без скачивания.

## Снимки событий Vantor и Planet

Карта «Снимки событий» показывает снимки чрезвычайных событий из двух
открытых каталогов STAC. Каталоги сверены 25 октября 2026 года, в них
18 событий - 11 у Vantor и 7 у Planet.

- Vantor Open Data (прежде Maxar Open Data) - каталог
  `vantor-opendata.s3.amazonaws.com/events/catalog.json`, по коллекции
  на событие. Снимок - полоса WorldView одним облачным GeoTIFF
  в EPSG:4326 с признаком «до» или «после» события. Лицензия
  в каталоге и у снимков - CC-BY-NC-4.0.
- Planet Disaster Data на Source Cooperative - каталог
  `data.source.coop/planet/disasterdata/catalog.json`. Снимки после
  события - сцены PlanetScope, SkySat и Pelican в UTM, до события -
  квадраты квартальной мозаики Planet в EPSG:3857. Лицензия - CC BY-NC
  4.0, © Planet Labs PBC, контакт crisis-response@planet.com.

Ключ не нужен. Модуль снимки не хранит и не передаёт. Части файлов
приходят по запросам Range у видимой части Земли, в дисковый кэш
QGIS они не пишутся. Лицензия разрешает только некоммерческое
использование и требует подпись. Подпись источника события стоит
в углу вида, условие названо в окне «Снимки событий» и в руководстве.
«В проект QGIS…» добавляет снимки растрами по сети с подписью
в метаданных слоя, файлы не пишутся.

## Марс и Луна

С 25 октября 2026 года снимки и высоты Марса и Луны лежат в двух
хранилищах, общих с PlanetX Lite, - [planetx-bodies-imagery](https://github.com/Valery35/planetx-bodies-imagery)
и [planetx-bodies-terrain](https://github.com/Valery35/planetx-bodies-terrain).
Тайлы Web Mercator 256 × 256 в разметке XYZ, уровни 0-7, загружаются
по одному тайлу через сеть и кэш QGIS. Задачи нарезки и описание
источников лежат в самих хранилищах.

Снимки Марса - цветная мозаика Viking MDIM2.1 NASA и USGS в тайлах
базовых карт OpenPlanetaryMap. Это сообщество, которое публикует тайлы
планетных данных для веб-карт. Тайлы перенесены без перекодирования,
ряды переведены из разметки TMS в XYZ. Страница базовых карт
[OPM Basemaps](https://github.com/openplanetary/opm/wiki/OPM-Basemaps)
просит подпись «NASA/Viking/USGS». Условий использования она
не называет. Сверено 1 октября 2026 года.

Снимки Луны - LRO LROC WAC Global Morphology Mosaic 100 м USGS
Astrogeology (NASA, GSFC, Arizona State University), серые PNG.
До 1.13.1 Луна была картой альбедо LOLA с отмывкой OpenPlanetaryMap,
около 670 м на пиксель.

Высоты Марса - мозаика MGS MOLA DEM 463 м USGS Astrogeology, высоты
над ареоидом, сфера 3396.19 км. Высоты Луны - мозаика LRO LOLA DEM
118 м, высоты над сферой радиусом 1737.4 км. Данные миссий NASA
находятся в общественном достоянии, NASA просит указывать источник.
Тайлы - в записи Terrarium. До 1.13.1 высоты были тайлами уровней 0-5
из сеток PDS Geosciences Node (MOLA MEGDR 32 точки на градус, LOLA GDR
64 точки на градус) в хранилище planetx-terrain. Они остаются там для
прежних версий модуля.

## Другие тела

Снимки остальных тел меню «Тело» нарезаны из глобальных мозаик
в простой цилиндрической проекции. Мозаики выбраны 1 октября 2026
года, адреса проверены в тот же день.

| Тело | Мозаика | Пиксель мозаики |
|---|---|---|
| Меркурий | MESSENGER MDIS Basemap MD3 Color, USGS | 665 м |
| Венера | Magellan C3-MDIR ClrTopo, USGS | 6.6 км |
| Юпитер | Cassini, PIA07782, NASA Photojournal | около 120 км |
| Ио | Galileo SSI и Voyager, цветная, USGS | 1 км |
| Европа | Voyager и Galileo SSI, USGS | 500 м |
| Ганимед | Voyager и Galileo SSI, цветная, USGS | 1.4 км |
| Каллисто | Voyager и Galileo SSI, USGS | 1 км |
| Мимас | Cassini, PIA17214, NASA Photojournal | 216 м |
| Энцелад | Cassini ISS, USGS | 110 м |
| Тефия | Cassini ISS, USGS | 293 м |
| Диона | Cassini ISS и Voyager, USGS | 154 м |
| Рея | Cassini ISS и Voyager, USGS | 417 м |
| Титан | Cassini ISS, ближний ИК, USGS | 4 км |
| Япет | Cassini ISS и Voyager, USGS | 803 м |
| Церера | Dawn FC, USGS | 400 м |
| Веста | Dawn FC HAMO, USGS | 60 м |

Мозаики USGS лежат на `planetarymaps.usgs.gov/mosaic/`, описания -
на страницах Astropedia `astrogeology.usgs.gov/search`. По описаниям
у одних мозаик ограничений использования нет, у других USGS просит
указать авторов. Подпись каждого тела называет миссию, институты
и USGS. Карты Юпитера и Мимаса - изображения NASA Photojournal,
подпись взята из строки Credit страницы.

Глобальной карты Сатурна в общественном достоянии не нашлось.
Карта Björn Jónsson - работа частного лица без указанной лицензии,
поэтому Сатурна в меню нет. Фобос сильно несферичен, его мозаика
на сфере исказилась бы, его тоже нет. Мозаики Плутона, Харона
и Тритона по съёмке New Horizons и Voyager 2 не покрывают 24-33 %
шара, по решению автора от 1 октября 2026 года в меню только тела,
снятые целиком.

Из мозаик `tools/build_body_imagery.py` нарезает тайлы JPEG в сетке
Web Mercator, они лежат в хранилище
[planetx-terrain](https://github.com/Valery35/planetx-terrain)
в папке `imagery` и загружаются по одному тайлу.

## Другие открытые покрытия

Открытых глобальных космоснимков детальнее 10 м нет. Ниже два
источника, которые можно завести подключением XYZ Tiles в QGIS.

- **NASA GIBS.** Blue Marble около 500 м, ежедневные снимки MODIS
  и VIIRS 250-375 м. NASA открывает данные полностью и просит указать
  источник. [Условия](https://nasa-gibs.github.io/gibs-api-docs/).
- **EOxCloudless, Sentinel-2 без облаков.** 10 м. Свободно только для
  некоммерческого использования по CC BY-NC-SA 4.0, то есть для науки,
  обучения, некоммерческих организаций и личного использования. Для
  коммерческой работы нужна лицензия EOX.
  [Условия](https://cloudless.eox.at/documentation/license).

## Готовые источники меню «Основа»

С 0.78.0 меню «Основа» - «Готовые источники» добавляет подложки
одним щелчком, решение автора от 13 октября 2026 года. Адреса
проверены тайлом у Перми в тот же день.

| Источник | Условия | Предупреждение |
|---|---|---|
| Google | [Google Maps Platform Terms](https://cloud.google.com/maps-platform/terms) | есть |
| Bing | [Microsoft Bing Maps Terms](https://www.microsoft.com/en-us/maps/product/terms) | есть |
| Яндекс | [Условия использования Яндекс Карт](https://yandex.ru/legal/maps_termsofuse/) | есть |
| 2ГИС | [Правовая информация 2ГИС](https://law.2gis.ru/) | есть |
| OpenTopoMap | [CC-BY-SA, данные OpenStreetMap и SRTM](https://opentopomap.org/about) | нет |
| Esri World Topo Map | [Esri Master License Agreement](https://www.esri.com/en-us/legal/terms/full-master-agreement) | нет |
| Esri - улицы, светло-серая и тёмно-серая карты, National Geographic, океаны, рельеф, отмывка, физическая карта | [Esri Master License Agreement](https://www.esri.com/en-us/legal/terms/full-master-agreement), как у World Imagery | нет |
| OSM Гуманитарная (HOT), OSM Франция | [правила серверов OpenStreetMap France](https://www.openstreetmap.fr/fonds-de-carte/), данные ODbL | нет |
| CyclOSM | [правила тайлов OSMF](https://operations.osmfoundation.org/policies/tiles/), данные ODbL | нет |
| NASA Blue Marble | [открытые данные NASA](https://www.earthdata.nasa.gov/engage/open-data-services-software-policies), подпись NASA GIBS | нет |
| USGS - снимки, снимки с картой, топокарта, отмывка, только США | [общественное достояние США](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits), подпись USGS The National Map | нет |

Прямые адреса тайлов Google, Bing, Яндекса и 2ГИС используются
в обход их программных интерфейсов с ключами, условия этих сервисов
такой доступ не разрешают. Поэтому перед первым добавлением окно
говорит об этом и даёт ссылку на условия. Источник добавляется только
по решению пользователя, ответственность за использование на нём.
До 13 октября 2026 года эти источники в PlanetX не предлагались.

Подложки Esri, OSM Франции, CyclOSM, Blue Marble и USGS добавлены
18 октября 2026 года по списку модуля basemaps RustGIS, адреса
проверены тайлом у Перми, у USGS - у Денвера. OSM Germany не взята -
её правила ограничивают коммерческое и частое использование. К серверам
OpenStreetMap France идёт не больше двух запросов сразу, как к
серверам OpenStreetMap.

Открытые национальные карты добавлены 6 ноября 2026 года по списку
opengeos/qgis-basemaps (лицензия MIT). Адреса и уровни проверены
тайлами Берлина, Берна и Амстердама в тот же день, условия сверены
на сайтах владельцев.

| Источник | Условия | Подпись |
|---|---|---|
| TopPlusOpen BKG | [Datenlizenz Deutschland Namensnennung 2.0](https://gdz.bkg.bund.de/index.php/default/wmts-topplusopen-wmts-topplus-open.html), бесплатно, без регистрации | © BKG (2026) dl-de/by-2-0 |
| basemap.de BKG | [открытые данные basemap.de](https://basemap.de/open-data/), CC BY 4.0 | © GeoBasis-DE / BKG (2026) CC BY 4.0 |
| swisstopo - карта, серая карта, SWISSIMAGE | [условия FSDI](https://www.geo.admin.ch/en/general-terms-of-use-fsdi) - бесплатно, без регистрации, настольные программы - честное использование | © swisstopo |
| PDOK - карта, серая, пастель, аэрофото | [PDOK](https://www.pdok.nl/copyright), CC BY 4.0 | © Kadaster, PDOK, © Beeldmateriaal Nederland |

Карты basemap.de, swisstopo и PDOK - районные. Вне своей страны и
мельче уровня, где страна не меньше половины тайла, модуль берёт
тайлы Esri World Topo Map, у аэрофото - World Imagery. CARTO
(Positron, Dark Matter, Voyager) не взят - с ноября 2026 года
вместо тайла приходит картинка «API KEY REQUIRED». OpenSnowMap не взят -
условий пользования тайлами на сайте нет. OpenFireMap не взят - сервер
отвечает 404. Strava требует входа, OpenAIP - некоммерческая лицензия,
OneMapSG v3 закрыт, Gaode - китайские координаты GCJ-02 со сдвигом.

## Наложения карт

Категория «Наложения карт» каталога «Добавить данные» с 18 октября
2026 года - прозрачные тайлы XYZ поверх подложки, их рисует QGIS
в картинке наложения. Тайлы просятся только для видимого места.

| Наложение | Условия | Подпись |
|---|---|---|
| Морские знаки OpenSeaMap | [OpenSeaMap](https://openseamap.org/), данные CC-BY-SA | © OpenSeaMap contributors |
| Пешие, велосипедные, конные маршруты, маршруты для горного велосипеда и горнолыжные трассы Waymarked Trails (последние три - с 6 ноября 2026 года) | [условия Waymarked Trails](https://hiking.waymarkedtrails.org/#help-legal), стиль CC-BY-SA, данные ODbL | © OpenStreetMap contributors, © waymarkedtrails.org |

OpenRailwayMap не взят, решение автора от 18 октября 2026 года.
Железные дороги уже есть строкой векторной основы OpenFreeMap,
а правила OpenRailwayMap требуют свой User-Agent программы, тайлы же
читает QGIS со своим заголовком. Подписи и дороги Esri не взяты -
они плоско в картинке повторяют надписи и линии векторной основы.

## Кадастр Росреестра - НСПД

Слой «Кадастр Росреестра» - земельные участки WMS Национальной системы
пространственных данных (https://nspd.gov.ru/), слой 36048. Служба
отдаёт картинки только с заголовком Referer адреса карты НСПД
и отказывает на частые запросы, модуль просит тайлы по одному с паузой
0.5 с. Сертификат сервера выдан Russian Trusted Sub CA Минцифры.
Корневой сертификат Russian Trusted Root CA (SHA-1
8FF915CCAB7BC16F8C5C8099D53E0E115B3AEC2F) скачан с gu-st.ru, страницы
Госуслуг, и лежит в модуле, `planetx/data/russian_trusted_root_ca.pem`.
Он действует только на запросы модуля к nspd.gov.ru. Подпись на экране -
Rosreestr NSPD. Сведения об участке под щелчком - запрос GetFeatureInfo
той же службы, ответ GeoJSON с номером, адресом, площадью, категорией,
видом использования, правами и кадастровой стоимостью. Запрос один на
щелчок пользователя. Пользовательского соглашения на сайте НСПД
13 октября 2026 года не нашлось - ни на главной странице, ни в подвале,
ни на карте. Сведения публичной кадастровой карты сайт показывает
любому посетителю без входа, в подвале есть «Встраиваемый
картографический компонент». Отдельного разрешения на запросы из
сторонних программ не найдено.

## Своя подложка

Подключение добавляется в обозревателе QGIS, в разделе **XYZ Tiles**,
или окном «Новый источник тайлов» меню «Основа». Подключение из
обозревателя появляется в списке подложек при следующем открытии
окна глобуса. Условия использования снимков своего подключения задаёт
его владелец.
