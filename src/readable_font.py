"""Five-by-seven bitmap lettering for the title card and sprite HUD."""
FONT = {
    "A":"0E11111F111111", "B":"1E11111E11111E", "C":"0F10101010100F",
    "D":"1E11111111111E", "E":"1F10101E10101F", "F":"1F10101E101010",
    "G":"0E11101711110F", "H":"1111111F111111", "I":"0E04040404040E",
    "J":"0702020212120C", "K":"11121418141211", "L":"1010101010101F",
    "M":"111B1515111111", "N":"11191513111111", "O":"0E11111111110E",
    "P":"1E11111E101010", "Q":"0E11111115120D", "R":"1E11111E141211",
    "S":"0F10100E01011E", "T":"1F040404040404", "U":"1111111111110E",
    "V":"11111111110A04", "W":"11111115151B11", "X":"11110A040A1111",
    "Y":"11110A04040404", "Z":"1F01020408101F",
    "0":"0E11131519110E", "1":"040C040404040E", "2":"0E11010204081F",
    "3":"1E01010601111E", "4":"02060A121F0202", "5":"1F10101E01011E",
    "6":"0E10101E11110E", "7":"1F010204080808", "8":"0E11110E11110E",
    "9":"0E11110F01010E", "-":"0000001F000000", "+":"0004041F040400",
}


def install_font(chr_data, glyphs):
    """Replace letter tiles in both planes without changing tile IDs."""
    for index, glyph in enumerate(glyphs):
        if glyph not in FONT:
            continue
        rows = bytes(value << 2 for value in bytes.fromhex(FONT[glyph])) + b"\0"
        start = 4096 + index * 16
        chr_data[start:start+16] = rows + rows
