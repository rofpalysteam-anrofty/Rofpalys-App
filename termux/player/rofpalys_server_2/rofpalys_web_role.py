# -*- coding: utf-8 -*-
# Rofpalys Server 2 - which of the two servers this folder is (this file is the ONLY difference between rofpalys_server_1 and rofpalys_server_2)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""rofpalys_server_1 = the server of phone A (the one in use).  rofpalys_server_2 = the server of phone B (the one that is kept: the 2nd / backup server).
Both run the same program; the number decides the song ids (so two phones never mix up ids), the text of the banner and the name in the server list."""
ROLE = 2
FOLDER = "rofpalys_server_2"
NAME = "server 2"
COMMAND = "rofpalys server 2"
OTHER_COMMAND = "rofpalys server 1"
OTHER_ROLE = 1
PHONE = "B"

# END-OF-FILE rofpalys_web_role.py
