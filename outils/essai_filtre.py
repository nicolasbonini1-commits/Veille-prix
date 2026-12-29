"""Essais du filtre : python3 outils/essai_filtre.py. Titres écrits pour l'essai, sur le modèle des annonces courantes."""
from filtre_dealabs import juger, offres_du_mail
C, V, R, H = "CONFORME", "A_VERIFIER", "REJETE", "HORS_SUJET"
CAS = [
 ("référence exacte", 'PC Portable 14" Dell Latitude 5430 - FHD IPS, i5-1245U, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 482, C),
 ("référence, 256 Go", 'PC portable 14" Dell Latitude 5430 - FHD, i5-1235U 1,3 GHz, 16 Go RAM, 256 Go SSD, Windows 11', 299, R),
 ("i7 32 Go 1 To", 'PC Portable 14" Latitude 5430 - FHD, i7-1265U @ 1,7 GHz, 32 Go RAM, 1 To SSD, Windows 11, AZERTY', 459, C),
 ("i5-13420H", 'PC Portable 15,3" Lenovo - WUXGA IPS, Intel Core i5-13420H, 16 Go DDR5-SDRAM, 512 Go SSD, 50 Wh, Windows 11', 475.3, V),
 ("ordre inverse RAM", 'PC Portable 15.6" X - FHD, Ryzen 5 7430U, RAM 16 Go, SSD 512 Go, Windows 11, AZERTY', 449, C),
 ("collé 16Go", 'PC Portable 14" Y FHD i5-1335U 16Go RAM 512Go SSD W11 AZERTY', 500, C),
 ("Ryzen 5 40", 'PC Portable 15,6" Z - Full HD IPS, Ryzen 5 40, RAM 16 Go, SSD 512 Go, 47 Wh, Windows 11, AZERTY', 425, R),
 ("Ryzen 5 7520U", 'PC Portable 16" Z - WUXGA IPS, Ryzen 5 7520U, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 429, R),
 ("8 Go", 'PC Portable 16" Z - WUXGA IPS, Core 5 120U, 8 Go RAM, 512 Go SSD, Windows 11, AZERTY', 399, R),
 ("sans OS", 'PC Portable 14" Z - OLED 120Hz, Intel Core 5-120U, RAM 16 Go, SSD 512 Go, Sans OS', 549, R),
 ("QWERTY", 'PC portable 16.1" Z - FHD Intel Core i5-12450H, 16 Go DDR4, SSD 512 Go, QWERTY, Windows 11', 303, R),
 ("TN", 'PC Portable 15,6" Z - Full HD TN, i5-1335U, RAM 16 Go, SSD 512 Go, Windows 11, AZERTY', 390, R),
 ("Snapdragon", 'PC Portable 16" Z - Snapdragon X1, 16 Go RAM, SSD 512 Go, IPS FHD+, AZERTY, Windows 11', 529, R),
 ("11e génération", 'PC Portable 14" Latitude 5420 - FHD, i5-1145G7, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 370, R),
 ("10e génération", 'PC Portable 15,6" ThinkPad - FHD Intel i5 10310U, RAM 16 Go, SSD 512 Go, Windows 11, AZERTY', 449, R),
 ("trop cher", 'PC Portable 14" Z - FHD, i5-1335U, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 551, R),
 ("1 To à 590", 'PC Portable 14" Z - FHD, i5-1335U, 16 Go RAM, 1 To SSD, Windows 11, AZERTY', 590, C),
 ("processeur vague", 'PC portable 15,6" HP - Ryzen 5, RAM 16 Go, SSD 512 Go', 399.99, V),
 ("i7 150U mal écrit", 'PC Portable 17" Z - IPS FHD, i7 150U, RAM 16 Go, SSD 512 Go, Windows 11, AZERTY', 475, V),
 ("processeur inconnu", 'PC Portable 14" Z - FHD, i5-1350P, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 500, V),
 ("N150", 'PC Portable 15,6" Z - FHD, Intel N150, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 250, R),
 ("2 x 8 Go", 'PC Portable 14" Z - FHD, i5-1335U, 2 x 8 Go RAM, SSD 512 Go, Windows 11, AZERTY', 500, C),
 ("16/512 Go", 'PC Portable 14" Z - FHD, i5-1335U, 16/512 Go, Windows 11, AZERTY', 500, C),
 ("Ultra 5 sans score", 'PC Portable 14" Z - OLED, Intel Core Ultra 5 125H, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', 549, V),
 ("prix absent", 'PC Portable 14" Z - FHD, i5-1335U, 16 Go RAM, 512 Go SSD, Windows 11, AZERTY', None, V),
 ("lessive", "Bouteille de Lessive liquide - de 1.35L", 2.6, H),
 ("sacoche", 'Sacoche pour PC portable 15,6"', 20, H),
 ("barrette", "Barrette de RAM SODIMM 16 Go pour PC portable", 60, H),
]
rate = 0
for nom, titre, prix, attendu in CAS:
    j = juger(titre, prix); ok = j["verdict"] == attendu; rate += not ok
    print("ok " if ok else "NON", f"{nom:22}", j["verdict"], "|", "; ".join(j["rejets"] or j["manques"]), "|", "; ".join(j["plus"]))
print(f"{len(CAS) - rate}/{len(CAS)} conformes à l'attendu"); raise SystemExit(rate > 0)
