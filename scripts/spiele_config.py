"""Stammdaten je Spiel: Farbe, Start der Rampe, Plattformen im Zeitverlauf, Logo-Suchbegriff."""

# plattformen: Liste (ab_monat, "PC/Konsole/Mobile"); gilt ab diesem Monat
# rampe_ab: Monat, ab dem linear von 0 bis zum ersten Beleg hochgerechnet wird (Release/Durchbruch)
SPIELE = {
    "League of Legends": dict(farbe="#C89B3C", rampe_ab=None, plattformen=[("2009-10", "PC")], logo="League of Legends logo"),
    "Minecraft":         dict(farbe="#62B47A", rampe_ab=None, plattformen=[("2009-01", "PC/Konsole/Mobile")], logo="Minecraft logo"),
    "Fortnite":          dict(farbe="#9D4DFF", rampe_ab="2017-09", plattformen=[("2017-09", "PC/Konsole"), ("2018-04", "PC/Konsole/Mobile")], logo="Fortnite logo"),
    "Roblox":            dict(farbe="#E2231A", rampe_ab=None, plattformen=[("2006-09", "PC/Mobile"), ("2015-10", "PC/Konsole/Mobile")], logo="Roblox logo"),
    "Call of Duty":      dict(farbe="#5A6B3C", rampe_ab=None, plattformen=[("2003-10", "PC/Konsole"), ("2019-10", "PC/Konsole/Mobile")], logo="Call of Duty logo"),
    "World of Warcraft": dict(farbe="#1F6FB5", rampe_ab=None, plattformen=[("2004-11", "PC")], logo="World of Warcraft logo"),
    "Dota 2":            dict(farbe="#A8261B", rampe_ab=None, plattformen=[("2013-07", "PC")], logo="Dota 2 logo"),
    "Counter-Strike":    dict(farbe="#DE9B35", rampe_ab=None, plattformen=[("2012-08", "PC")], logo="Counter-Strike Global Offensive logo"),
    "Valorant":          dict(farbe="#FF4655", rampe_ab="2020-06", plattformen=[("2020-06", "PC"), ("2024-06", "PC/Konsole")], logo="Valorant logo"),
    "Apex Legends":      dict(farbe="#B93038", rampe_ab=None, plattformen=[("2019-02", "PC/Konsole")], logo="Apex Legends logo"),
    "CityVille":         dict(farbe="#3FA7D6", rampe_ab=None, plattformen=[("2010-12", "PC")], logo="CityVille logo"),
    "FarmVille":         dict(farbe="#7CB518", rampe_ab=None, plattformen=[("2009-06", "PC")], logo="FarmVille logo"),
    "Texas HoldEm Poker":dict(farbe="#0B7A3E", rampe_ab=None, plattformen=[("2007-07", "PC/Mobile")], logo="Zynga Poker logo"),
    "Angry Birds":       dict(farbe="#D7263D", rampe_ab="2009-12", plattformen=[("2009-12", "Mobile")], logo="Angry Birds logo"),
    "Candy Crush Saga":  dict(farbe="#F15BB5", rampe_ab="2012-04", plattformen=[("2012-04", "PC/Mobile")], logo="Candy Crush Saga logo"),
    "Pokémon GO":        dict(farbe="#FFCB05", rampe_ab=None, plattformen=[("2016-07", "Mobile")], logo="Pokemon GO logo"),
    "Honor of Kings":    dict(farbe="#D4A017", rampe_ab=None, plattformen=[("2015-11", "Mobile")], logo="Honor of Kings logo"),
    "PUBG Mobile":       dict(farbe="#F2A900", rampe_ab="2018-03", plattformen=[("2018-03", "Mobile")], logo="PUBG Mobile logo"),
    "Subway Surfers":    dict(farbe="#00A6ED", rampe_ab="2012-05", plattformen=[("2012-05", "Mobile")], logo="Subway Surfers logo"),
    "Among Us":          dict(farbe="#C51111", rampe_ab="2020-06", plattformen=[("2018-06", "PC/Mobile"), ("2020-12", "PC/Konsole/Mobile")], logo="Among Us logo"),
    "Mobile Legends":    dict(farbe="#3D5AFE", rampe_ab=None, plattformen=[("2016-07", "Mobile")], logo="Mobile Legends logo"),
    "GTA 5":             dict(farbe="#2E9E4F", rampe_ab=None, plattformen=[("2013-09", "Konsole"), ("2015-04", "PC/Konsole")], logo="Grand Theft Auto V logo"),
    "GTA 6":             dict(farbe="#FF5EA8", rampe_ab=None, plattformen=[("2026-11", "Konsole")], logo="Grand Theft Auto VI logo"),
}
