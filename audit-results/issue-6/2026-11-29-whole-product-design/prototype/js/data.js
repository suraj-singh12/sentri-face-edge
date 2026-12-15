// Fictional demonstration data. Every person, place and event is invented; portraits are synthetic.
window.SF_DATA = {
 "people": [
  {
   "id": "p01",
   "name": "Luca Ferraro",
   "role": "Dock Worker",
   "country": "Italy",
   "tag": "regular",
   "state": "active",
   "photo": "p01.jpg"
  },
  {
   "id": "p02",
   "name": "Adaeze Nwosu",
   "role": "Shift Lead",
   "country": "Nigeria",
   "tag": "important",
   "state": "active",
   "photo": "p02.jpg"
  },
  {
   "id": "p03",
   "name": "Henrik Dahl",
   "role": "Harbour Master",
   "country": "Denmark",
   "tag": "important",
   "state": "active",
   "photo": "p03.jpg",
   "fav": true,
   "refs": [
    "p03v2.jpg"
   ]
  },
  {
   "id": "p04",
   "name": "Meera Krishnan",
   "role": "Customs Officer",
   "country": "India",
   "tag": "important",
   "state": "active",
   "photo": "p04.jpg",
   "fav": true
  },
  {
   "id": "p05",
   "name": "Kenji Watanabe",
   "role": "Security Officer",
   "country": "Japan",
   "tag": "regular",
   "state": "active",
   "photo": "p05.jpg"
  },
  {
   "id": "p06",
   "name": "Leyla Demir",
   "role": "Logistics Manager",
   "country": "Turkey",
   "tag": "important",
   "state": "active",
   "photo": "p06.jpg",
   "fav": true,
   "note": {
    "text": "Logistics manager since 2023. Handles berth scheduling and supplier contracts.",
    "mention": null
   },
   "refs": [
    "p06v3.jpg"
   ]
  },
  {
   "id": "p07",
   "name": "Stefan Kowalczyk",
   "role": "Marine Surveyor",
   "country": "Poland",
   "tag": "regular",
   "state": "active",
   "photo": "p07.jpg"
  },
  {
   "id": "p08",
   "name": "Camila Reyes",
   "role": "Freight Agent",
   "country": "Mexico",
   "tag": "regular",
   "state": "active",
   "photo": "p08.jpg"
  },
  {
   "id": "p09",
   "name": "Joris van Leeuwen",
   "role": "Crane Operator",
   "country": "Netherlands",
   "tag": "regular",
   "state": "active",
   "photo": "p09.jpg"
  },
  {
   "id": "p10",
   "name": "Mei-Lin Chen",
   "role": "Auditor",
   "country": "Taiwan",
   "tag": "regular",
   "state": "active",
   "photo": "p10.jpg"
  },
  {
   "id": "p11",
   "name": "Samuel Boateng",
   "role": "IT Contractor",
   "country": "Ghana",
   "tag": "regular",
   "state": "active",
   "photo": "p11.jpg"
  },
  {
   "id": "p12",
   "name": "Ingrid Solberg",
   "role": "Ship Agent",
   "country": "Norway",
   "tag": "regular",
   "state": "active",
   "photo": "p12.jpg"
  },
  {
   "id": "p13",
   "name": "Aoife Brennan",
   "role": "Stevedore",
   "country": "Ireland",
   "tag": "regular",
   "state": "active",
   "photo": "p13.jpg"
  },
  {
   "id": "p14",
   "name": "Desmond Clarke",
   "role": "Foreman",
   "country": "Jamaica",
   "tag": "important",
   "state": "active",
   "photo": "p14.jpg"
  },
  {
   "id": "p15",
   "name": "Soo-jin Park",
   "role": "Inspector",
   "country": "South Korea",
   "tag": "regular",
   "state": "active",
   "photo": "p15.jpg"
  },
  {
   "id": "p16",
   "name": "Dragan Petrović",
   "role": "Truck Driver",
   "country": "Serbia",
   "tag": "regular",
   "state": "active",
   "photo": "p16.jpg",
   "note": {
    "text": "Regular Tuesday deliveries to Warehouse 4, bay 3.",
    "mention": null
   }
  },
  {
   "id": "p17",
   "name": "Harpreet Singh Gill",
   "role": "Gate Supervisor",
   "country": "India",
   "tag": "important",
   "state": "active",
   "photo": "p17.jpg"
  },
  {
   "id": "p18",
   "name": "Elias Lindholm",
   "role": "Deckhand",
   "country": "Sweden",
   "tag": "regular",
   "state": "active",
   "photo": "p18.jpg"
  },
  {
   "id": "p19",
   "name": "Rosa Jiménez",
   "role": "Canteen Manager",
   "country": "Colombia",
   "tag": "regular",
   "state": "active",
   "photo": "p19.jpg"
  },
  {
   "id": "p20",
   "name": "Unidentified man, east fence",
   "role": "Unknown",
   "country": "Belgium",
   "tag": "watch",
   "state": "active",
   "photo": "p20.jpg",
   "fav": true,
   "note": {
    "text": "Report to the duty supervisor if seen again. Last challenged by",
    "mention": "p17"
   }
  },
  {
   "id": "p21",
   "name": "Irina Volkova",
   "role": "Visitor",
   "country": "Latvia",
   "tag": "regular",
   "state": "archived",
   "photo": "p21.jpg"
  },
  {
   "id": "p22",
   "name": "Karim Haddad",
   "role": "Freight Broker",
   "country": "Lebanon",
   "tag": "watch",
   "state": "active",
   "photo": "p22.jpg",
   "fav": true,
   "note": {
    "text": "Freight broker, no contract with the port. Three lobby visits in November, each without an appointment. Always asks for",
    "mention": "p06"
   }
  },
  {
   "id": "p23",
   "name": "Naomi Tavares",
   "role": "Courier",
   "country": "Portugal",
   "tag": "regular",
   "state": "active",
   "photo": "p23.jpg"
  },
  {
   "id": "p24",
   "name": "Walter Brandt",
   "role": "Night Guard",
   "country": "Germany",
   "tag": "regular",
   "state": "active",
   "photo": "p24.jpg"
  },
  {
   "id": "p25",
   "name": "Katarzyna Nowak",
   "role": "Warehouse Lead",
   "country": "Poland",
   "tag": "regular",
   "state": "active",
   "photo": "p25.jpg"
  },
  {
   "id": "p26",
   "name": "Emmanuel Okoro",
   "role": "Tug Skipper",
   "country": "Nigeria",
   "tag": "regular",
   "state": "active",
   "photo": "p26.jpg"
  },
  {
   "id": "p27",
   "name": "Margaret Whitfield",
   "role": "Port Director",
   "country": "United Kingdom",
   "tag": "important",
   "state": "active",
   "photo": "p27.jpg",
   "fav": true,
   "note": {
    "text": "Port Director. Normally accompanied on site walks.",
    "mention": null
   },
   "refs": [
    "p27v2.jpg",
    "p27v3.jpg"
   ]
  },
  {
   "id": "p28",
   "name": "Colin Fraser",
   "role": "Yard Supervisor",
   "country": "United Kingdom",
   "tag": "regular",
   "state": "active",
   "photo": "p28.jpg"
  },
  {
   "id": "p29",
   "name": "Anjali Deshmukh",
   "role": "Planner",
   "country": "India",
   "tag": "regular",
   "state": "active",
   "photo": "p29.jpg"
  },
  {
   "id": "p30",
   "name": "Man in grey hood, Car Park East",
   "role": "Unknown",
   "country": "France",
   "tag": "watch",
   "state": "active",
   "photo": "p30.jpg",
   "fav": true,
   "note": {
    "text": "Not identified. Seen twice near the staff entrance, both times with",
    "mention": "p36"
   }
  },
  {
   "id": "p31",
   "name": "Rodrigo Tanaka",
   "role": "Site Engineer",
   "country": "Brazil",
   "tag": "regular",
   "state": "active",
   "photo": "p31.jpg"
  },
  {
   "id": "p32",
   "name": "Freya Andersson",
   "role": "HR Officer",
   "country": "Sweden",
   "tag": "regular",
   "state": "active",
   "photo": "p32.jpg"
  },
  {
   "id": "p33",
   "name": "Gurdeep Sandhu",
   "role": "Finance Lead",
   "country": "Canada",
   "tag": "regular",
   "state": "active",
   "photo": "p33.jpg"
  },
  {
   "id": "p34",
   "name": "Piotr Zielinski",
   "role": "Taxi Driver",
   "country": "Poland",
   "tag": "regular",
   "state": "archived",
   "photo": "p34.jpg"
  },
  {
   "id": "p35",
   "name": "Siobhan Gallagher",
   "role": "Forklift Operator",
   "country": "Ireland",
   "tag": "regular",
   "state": "active",
   "photo": "p35.jpg"
  },
  {
   "id": "p36",
   "name": "Driver of white van",
   "role": "Unknown",
   "country": "Spain",
   "tag": "watch",
   "state": "active",
   "photo": "p36.jpg"
  },
  {
   "id": "p37",
   "name": "Giulia Romano",
   "role": "Dispatcher",
   "country": "Italy",
   "tag": "regular",
   "state": "active",
   "photo": "p37.jpg"
  },
  {
   "id": "p38",
   "name": "Anders Holm",
   "role": "Loading Bay Lead",
   "country": "Denmark",
   "tag": "regular",
   "state": "active",
   "photo": "p38.jpg"
  },
  {
   "id": "p39",
   "name": "Yusuf Kaya",
   "role": "Apprentice",
   "country": "Turkey",
   "tag": "regular",
   "state": "bin",
   "photo": "p39.jpg",
   "binDaysLeft": 30
  },
  {
   "id": "p40",
   "name": "Edward Langley",
   "role": "Insurance Assessor",
   "country": "United Kingdom",
   "tag": "regular",
   "state": "active",
   "photo": "p40.jpg"
  },
  {
   "id": "p41",
   "name": "Clara Voss",
   "role": "Insurance Assessor",
   "country": "Germany",
   "tag": "regular",
   "state": "active",
   "photo": "p41.jpg"
  },
  {
   "id": "p42",
   "name": "Tomás Herrera",
   "role": "Loss Adjuster",
   "country": "Spain",
   "tag": "regular",
   "state": "active",
   "photo": "p42.jpg"
  },
  {
   "id": "p43",
   "name": "Miriam Castellanos",
   "role": "Claims Manager",
   "country": "Argentina",
   "tag": "important",
   "state": "active",
   "photo": "p43.jpg"
  },
  {
   "id": "p44",
   "name": "Bartosz Wrona",
   "role": "Supplier Contact",
   "country": "Poland",
   "tag": "regular",
   "state": "active",
   "photo": null,
   "added": "2026-11-19",
   "noPhotoEvent": {
    "title": "Named on delivery note",
    "place": "Warehouse 4",
    "date": "2026-11-19"
   },
   "note": {
    "text": "Named as the supplier contact on three delivery notes. No photograph on file.",
    "mention": null
   }
  },
  {
   "id": "p45",
   "name": "Halima Yusuf",
   "role": "Relative",
   "country": "Nigeria",
   "tag": "regular",
   "state": "active",
   "photo": null,
   "noPhotoEvent": {
    "title": "Named on visitor form",
    "place": "Main Lobby",
    "date": "2026-11-20"
   },
   "note": {
    "text": "Listed as next of kin on a night-shift visitor form. No photograph on file.",
    "mention": null
   }
  },
  {
   "id": "p46",
   "name": "Visitor asking for logistics office",
   "role": "Unknown",
   "country": "Lebanon",
   "tag": "watch",
   "state": "merged",
   "mergedInto": "p22",
   "photo": "p22v2.jpg"
  }
 ],
 "events": [
  {
   "id": "e19",
   "title": "Perimeter camera still",
   "place": "Dock 7",
   "date": "2026-11-28",
   "context": null,
   "img": "e19.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p36",
     "note": "Van parked beside the Dock 7 service gate.",
     "photo": "p36v1.jpg"
    },
    {
     "p": "p30",
     "note": null,
     "photo": "p30v1.jpg"
    },
    {
     "p": "p22",
     "note": null,
     "photo": "p22v1.jpg"
    }
   ]
  },
  {
   "id": "e15",
   "title": "Car park conversation",
   "place": "Car Park East",
   "date": "2026-11-27",
   "context": "Public / group",
   "img": "e15.jpg",
   "w": 480,
   "h": 300,
   "members": [
    {
     "p": "p22",
     "note": "Handed Leyla Demir a folder. Conversation lasted about five minutes.",
     "photo": "p22v3.jpg"
    },
    {
     "p": "p06",
     "note": null,
     "photo": "p06v3.jpg"
    }
   ]
  },
  {
   "id": "e14",
   "title": "Second lobby visit",
   "place": "Main Lobby",
   "date": "2026-11-26",
   "context": "Public / group",
   "img": "e14.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p22",
     "note": "Third visit. Left a sealed envelope for Camila Reyes.",
     "photo": "p22v3.jpg"
    },
    {
     "p": "p08",
     "note": null,
     "photo": "p08v3.jpg"
    },
    {
     "p": "p21",
     "note": null,
     "photo": "p21v3.jpg"
    }
   ],
   "excluded": [
    [
     "p08",
     "p21"
    ]
   ]
  },
  {
   "id": "e13",
   "title": "Gate incident",
   "place": "Harbor Gate 2",
   "date": "2026-11-25",
   "context": "Public / group",
   "img": "e13.jpg",
   "w": 1200,
   "h": 300,
   "members": [
    {
     "p": "p17",
     "note": "Stopped the tailgating attempt.",
     "photo": "p17v3.jpg"
    },
    {
     "p": "p05",
     "note": null,
     "photo": "p05v3.jpg"
    },
    {
     "p": "p20",
     "note": "Tried to follow the courier through the turnstile.",
     "photo": "p20v3.jpg"
    },
    {
     "p": "p23",
     "note": null,
     "photo": "p23v3.jpg"
    },
    {
     "p": "p34",
     "note": null,
     "photo": "p34v3.jpg"
    }
   ],
   "excluded": [
    [
     "p20",
     "p17"
    ],
    [
     "p20",
     "p05"
    ],
    [
     "p34",
     "p20"
    ]
   ],
   "notes": "Tailgating attempt at the staff turnstile during the afternoon shift change. Courier and taxi driver were bystanders.",
   "media": [
    "p17v1.jpg",
    "p20v1.jpg"
   ]
  },
  {
   "id": "scene2",
   "title": "Insurance assessors' visit",
   "place": "Meeting Room B",
   "date": "2026-11-24",
   "context": "Ordinary / small",
   "img": "scene2.jpg",
   "w": 960,
   "h": 640,
   "scene": true,
   "members": [
    {
     "p": "p40",
     "note": null,
     "photo": "p40.jpg"
    },
    {
     "p": "p41",
     "note": null,
     "photo": "p41.jpg"
    },
    {
     "p": "p42",
     "note": null,
     "photo": "p42.jpg"
    },
    {
     "p": "p43",
     "note": null,
     "photo": "p43.jpg"
    }
   ]
  },
  {
   "id": "scene1",
   "title": "Loading bay check",
   "place": "Warehouse 4",
   "date": "2026-11-23",
   "context": "Ordinary / small",
   "img": "scene1.jpg",
   "w": 720,
   "h": 480,
   "scene": true,
   "members": [
    {
     "p": "p37",
     "note": null,
     "photo": "p37.jpg"
    },
    {
     "p": "p38",
     "note": null,
     "photo": "p38.jpg"
    },
    {
     "p": "p39",
     "note": null,
     "photo": "p39.jpg"
    }
   ]
  },
  {
   "id": "e20",
   "title": "Container re-inspection",
   "place": "Dock 7",
   "date": "2026-11-22",
   "context": "Ordinary / small",
   "img": "e20.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p04",
     "note": null,
     "photo": "p04v3.jpg"
    },
    {
     "p": "p15",
     "note": null,
     "photo": "p15v3.jpg"
    },
    {
     "p": "p09",
     "note": null,
     "photo": "p09v3.jpg"
    }
   ]
  },
  {
   "id": "e18",
   "title": "Harbour board preparation",
   "place": "Harbour Office",
   "date": "2026-11-21",
   "context": "Ordinary / small",
   "img": "e18.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p03",
     "note": null,
     "photo": "p03v3.jpg"
    },
    {
     "p": "p27",
     "note": null,
     "photo": "p27v3.jpg"
    },
    {
     "p": "p06",
     "note": null,
     "photo": "p06v3.jpg"
    }
   ]
  },
  {
   "id": "e10",
   "title": "Finance review",
   "place": "Meeting Room B",
   "date": "2026-11-20",
   "context": "Ordinary / small",
   "img": "e10.jpg",
   "w": 960,
   "h": 300,
   "members": [
    {
     "p": "p33",
     "note": null,
     "photo": "p33v2.jpg"
    },
    {
     "p": "p32",
     "note": null,
     "photo": "p32v2.jpg"
    },
    {
     "p": "p10",
     "note": null,
     "photo": "p10v2.jpg"
    },
    {
     "p": "p27",
     "note": null,
     "photo": "p27v2.jpg"
    }
   ]
  },
  {
   "id": "e16",
   "title": "Car park camera still",
   "place": "Car Park East",
   "date": "2026-11-20",
   "context": null,
   "img": "e16.jpg",
   "w": 480,
   "h": 300,
   "members": [
    {
     "p": "p30",
     "note": null,
     "photo": "p30v3.jpg"
    },
    {
     "p": "p36",
     "note": null,
     "photo": "p36v3.jpg"
    }
   ]
  },
  {
   "id": "e09",
   "title": "Yard safety walk",
   "place": "Dock 7",
   "date": "2026-11-19",
   "context": "Ordinary / small",
   "img": "e09.jpg",
   "w": 960,
   "h": 300,
   "members": [
    {
     "p": "p28",
     "note": null,
     "photo": "p28v3.jpg"
    },
    {
     "p": "p31",
     "note": "Flagged loose railing on gantry stairs.",
     "photo": "p31v3.jpg"
    },
    {
     "p": "p14",
     "note": null,
     "photo": "p14v3.jpg"
    },
    {
     "p": "p02",
     "note": null,
     "photo": "p02v3.jpg"
    }
   ],
   "history": [
    {
     "kind": "participants",
     "date": "2026-11-21",
     "by": "Daniel Osei",
     "text": "Changed face 2 from Colin Fraser to Rodrigo Tanaka.",
     "reason": "Wrong person selected during review; confirmed against the site engineer's badge photo."
    }
   ]
  },
  {
   "id": "e08",
   "title": "Tug crew briefing",
   "place": "Harbour Office",
   "date": "2026-11-18",
   "context": "Ordinary / small",
   "img": "e08.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p26",
     "note": null,
     "photo": "p26v3.jpg"
    },
    {
     "p": "p12",
     "note": null,
     "photo": "p12v3.jpg"
    },
    {
     "p": "p03",
     "note": null,
     "photo": "p03v3.jpg"
    }
   ]
  },
  {
   "id": "e17",
   "title": "Night shift handover",
   "place": "Control Room",
   "date": "2026-11-18",
   "context": "Ordinary / small",
   "img": "e17.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p05",
     "note": null,
     "photo": "p05v1.jpg"
    },
    {
     "p": "p24",
     "note": null,
     "photo": "p24v1.jpg"
    },
    {
     "p": "p02",
     "note": null,
     "photo": "p02v1.jpg"
    }
   ]
  },
  {
   "id": "e07",
   "title": "Car park camera still",
   "place": "Car Park East",
   "date": "2026-11-17",
   "context": null,
   "img": "e07.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p30",
     "note": "Spoke with the van driver through the window.",
     "photo": "p30v2.jpg"
    },
    {
     "p": "p36",
     "note": null,
     "photo": "p36v2.jpg"
    },
    {
     "p": "p22",
     "note": null,
     "photo": "p22v2.jpg"
    }
   ],
   "history": [
    {
     "kind": "relations",
     "date": "2026-11-19",
     "by": "Ruth Keller",
     "text": "Included the relationship between Karim Haddad and Driver of white van.",
     "reason": "Second camera angle shows them speaking."
    }
   ]
  },
  {
   "id": "e06",
   "title": "Lobby meeting",
   "place": "Main Lobby",
   "date": "2026-11-16",
   "context": "Public / group",
   "img": "e06.jpg",
   "w": 480,
   "h": 300,
   "members": [
    {
     "p": "p22",
     "note": "Second visit this month. Met Leyla Demir for about 15 minutes.",
     "photo": "p22v1.jpg"
    },
    {
     "p": "p06",
     "note": null,
     "photo": "p06v1.jpg"
    }
   ],
   "notes": "Visitor desk called the logistics office; meeting took place in the lobby seating area."
  },
  {
   "id": "e05",
   "title": "Canteen lunch",
   "place": "Staff Canteen",
   "date": "2026-11-14",
   "context": "Public / group",
   "img": "e05.jpg",
   "w": 960,
   "h": 300,
   "members": [
    {
     "p": "p19",
     "note": null,
     "photo": "p19v3.jpg"
    },
    {
     "p": "p13",
     "note": null,
     "photo": "p13v3.jpg"
    },
    {
     "p": "p01",
     "note": null,
     "photo": "p01v3.jpg"
    },
    {
     "p": "p18",
     "note": null,
     "photo": "p18v3.jpg"
    }
   ],
   "excluded": [
    [
     "p19",
     "p18"
    ]
   ]
  },
  {
   "id": "e04",
   "title": "Warehouse 4 stocktake",
   "place": "Warehouse 4",
   "date": "2026-11-13",
   "context": "Ordinary / small",
   "img": "e04.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p25",
     "note": null,
     "photo": "p25v2.jpg"
    },
    {
     "p": "p35",
     "note": null,
     "photo": "p35v2.jpg"
    },
    {
     "p": "p16",
     "note": "Waited at bay 3 during the count.",
     "photo": "p16v2.jpg"
    }
   ]
  },
  {
   "id": "e03",
   "title": "Container inspection, MV Aurelia",
   "place": "Dock 7",
   "date": "2026-11-12",
   "context": "Ordinary / small",
   "img": "e03.jpg",
   "w": 960,
   "h": 300,
   "members": [
    {
     "p": "p04",
     "note": "Sealed container 14 for secondary inspection.",
     "photo": "p04v1.jpg"
    },
    {
     "p": "p15",
     "note": null,
     "photo": "p15v1.jpg"
    },
    {
     "p": "p09",
     "note": null,
     "photo": "p09v1.jpg"
    },
    {
     "p": "p14",
     "note": null,
     "photo": "p14v1.jpg"
    }
   ],
   "notes": "Joint customs and port inspection of the MV Aurelia consignment."
  },
  {
   "id": "e02",
   "title": "Night shift handover",
   "place": "Control Room",
   "date": "2026-11-11",
   "context": "Ordinary / small",
   "img": "e02.jpg",
   "w": 720,
   "h": 300,
   "members": [
    {
     "p": "p05",
     "note": null,
     "photo": "p05v2.jpg"
    },
    {
     "p": "p24",
     "note": null,
     "photo": "p24v2.jpg"
    },
    {
     "p": "p02",
     "note": null,
     "photo": "p02v2.jpg"
    }
   ],
   "media": [
    "p05v3.jpg",
    "p24v3.jpg"
   ]
  },
  {
   "id": "e01",
   "title": "Berth 4 planning meeting",
   "place": "Meeting Room B",
   "date": "2026-11-10",
   "context": "Ordinary / small",
   "img": "e01.jpg",
   "w": 960,
   "h": 300,
   "members": [
    {
     "p": "p03",
     "note": null,
     "photo": "p03v1.jpg"
    },
    {
     "p": "p06",
     "note": "Presented the revised berth schedule.",
     "photo": "p06v1.jpg"
    },
    {
     "p": "p27",
     "note": null,
     "photo": "p27v1.jpg"
    },
    {
     "p": "p29",
     "note": "New planner; first week on site.",
     "photo": "p29v1.jpg"
    }
   ],
   "history": [
    {
     "kind": "event",
     "date": "2026-11-12",
     "by": "Morgan Hale",
     "text": "Changed place from Meeting Room A to Meeting Room B.",
     "reason": "Room booking record."
    }
   ]
  },
  {
   "id": "s30",
   "title": "Car park camera still",
   "place": "Car Park East",
   "date": "2026-11-09",
   "context": null,
   "img": "p30.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p30",
     "note": "Hood up; watched the staff entrance. Same spot as the white van.",
     "photo": "p30.jpg"
    }
   ]
  },
  {
   "id": "s36",
   "title": "Car park camera still",
   "place": "Car Park East",
   "date": "2026-11-09",
   "context": null,
   "img": "p36.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p36",
     "note": "Waited 40 minutes without making a delivery.",
     "photo": "p36.jpg"
    }
   ]
  },
  {
   "id": "s27",
   "title": "Board walk-through",
   "place": "Dock 7",
   "date": "2026-11-06",
   "context": "Public / group",
   "img": "p27.jpg",
   "w": 240,
   "h": 300,
   "withCount": 5,
   "members": [
    {
     "p": "p27",
     "note": null,
     "photo": "p27.jpg"
    }
   ]
  },
  {
   "id": "s24",
   "title": "Night patrol handover",
   "place": "Control Room",
   "date": "2026-11-05",
   "context": "Ordinary / small",
   "img": "p24.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p24",
     "note": null,
     "photo": "p24.jpg"
    }
   ]
  },
  {
   "id": "s22",
   "title": "Unannounced visit",
   "place": "Main Lobby",
   "date": "2026-11-04",
   "context": "Public / group",
   "img": "p22.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p22",
     "note": "Asked for the logistics manager by first name. No appointment.",
     "photo": "p22.jpg"
    }
   ]
  },
  {
   "id": "s21",
   "title": "Visitor desk sign-in",
   "place": "Main Lobby",
   "date": "2026-11-03",
   "context": "Public / group",
   "img": "p21.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p21",
     "note": "Said she was visiting a relative on the night shift.",
     "photo": "p21.jpg"
    }
   ]
  },
  {
   "id": "s20",
   "title": "Perimeter camera still",
   "place": "East Fence",
   "date": "2026-11-02",
   "context": null,
   "img": "p20.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p20",
     "note": "Stood at the fence line for about ten minutes, then left on foot.",
     "photo": "p20.jpg"
    }
   ]
  },
  {
   "id": "s17",
   "title": "Gate roster check",
   "place": "Harbor Gate 2",
   "date": "2026-10-28",
   "context": "Ordinary / small",
   "img": "p17.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p17",
     "note": null,
     "photo": "p17.jpg"
    }
   ]
  },
  {
   "id": "s16",
   "title": "Delivery, bay 3",
   "place": "Warehouse 4",
   "date": "2026-10-27",
   "context": "Ordinary / small",
   "img": "p16.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p16",
     "note": "Truck plate noted on the gate log.",
     "photo": "p16.jpg"
    }
   ]
  },
  {
   "id": "s15",
   "title": "Cargo inspection",
   "place": "Warehouse 4",
   "date": "2026-10-26",
   "context": "Ordinary / small",
   "img": "p15.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p15",
     "note": null,
     "photo": "p15.jpg"
    }
   ]
  },
  {
   "id": "s14",
   "title": "Toolbox talk",
   "place": "Warehouse 4",
   "date": "2026-10-23",
   "context": "Public / group",
   "img": "p14.jpg",
   "w": 240,
   "h": 300,
   "withCount": 6,
   "members": [
    {
     "p": "p14",
     "note": "Led the safety briefing.",
     "photo": "p14.jpg"
    }
   ]
  },
  {
   "id": "s13",
   "title": "Morning shift arrival",
   "place": "Harbor Gate 2",
   "date": "2026-10-22",
   "context": "Ordinary / small",
   "img": "p13.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p13",
     "note": null,
     "photo": "p13.jpg"
    }
   ]
  },
  {
   "id": "s12",
   "title": "Vessel clearance",
   "place": "Harbour Office",
   "date": "2026-10-21",
   "context": "Ordinary / small",
   "img": "p12.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p12",
     "note": null,
     "photo": "p12.jpg"
    }
   ]
  },
  {
   "id": "s11",
   "title": "Network repair",
   "place": "Control Room",
   "date": "2026-10-20",
   "context": "Ordinary / small",
   "img": "p11.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p11",
     "note": "Replaced the switch in rack 2.",
     "photo": "p11.jpg"
    }
   ]
  },
  {
   "id": "s10",
   "title": "Quarterly audit",
   "place": "Meeting Room B",
   "date": "2026-10-19",
   "context": "Ordinary / small",
   "img": "p10.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p10",
     "note": "Requested access logs for September.",
     "photo": "p10.jpg"
    }
   ]
  },
  {
   "id": "s09",
   "title": "Crane 3 maintenance",
   "place": "Dock 7",
   "date": "2026-10-15",
   "context": "Ordinary / small",
   "img": "p09.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p09",
     "note": null,
     "photo": "p09.jpg"
    }
   ]
  },
  {
   "id": "s08",
   "title": "Freight paperwork",
   "place": "Main Lobby",
   "date": "2026-10-14",
   "context": "Public / group",
   "img": "p08.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p08",
     "note": "Dropped off manifests for Reyes Freight.",
     "photo": "p08.jpg"
    }
   ]
  },
  {
   "id": "s07",
   "title": "Hull survey",
   "place": "Dry Dock",
   "date": "2026-10-13",
   "context": "Ordinary / small",
   "img": "p07.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p07",
     "note": null,
     "photo": "p07.jpg"
    }
   ]
  },
  {
   "id": "s06",
   "title": "Supplier meeting",
   "place": "Meeting Room B",
   "date": "2026-10-12",
   "context": "Ordinary / small",
   "img": "p06.jpg",
   "w": 240,
   "h": 300,
   "withCount": 3,
   "members": [
    {
     "p": "p06",
     "note": "Discussed revised delivery windows.",
     "photo": "p06.jpg"
    }
   ]
  },
  {
   "id": "s05",
   "title": "Night patrol handover",
   "place": "Control Room",
   "date": "2026-10-09",
   "context": "Ordinary / small",
   "img": "p05.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p05",
     "note": null,
     "photo": "p05.jpg"
    }
   ]
  },
  {
   "id": "s04",
   "title": "Customs inspection",
   "place": "Dock 7",
   "date": "2026-10-08",
   "context": "Ordinary / small",
   "img": "p04.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p04",
     "note": "Inspected two containers from MV Aurelia.",
     "photo": "p04.jpg"
    }
   ]
  },
  {
   "id": "s03",
   "title": "Harbour office visit",
   "place": "Harbour Office",
   "date": "2026-10-06",
   "context": "Ordinary / small",
   "img": "p03.jpg",
   "w": 240,
   "h": 300,
   "withCount": 2,
   "members": [
    {
     "p": "p03",
     "note": "Met the duty officer about berth 4.",
     "photo": "p03.jpg"
    }
   ]
  },
  {
   "id": "s01",
   "title": "Morning shift arrival",
   "place": "Harbor Gate 2",
   "date": "2026-10-05",
   "context": "Ordinary / small",
   "img": "p01.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p01",
     "note": "Badge checked at the gate.",
     "photo": "p01.jpg"
    }
   ]
  },
  {
   "id": "s02",
   "title": "Morning shift arrival",
   "place": "Harbor Gate 2",
   "date": "2026-10-05",
   "context": "Ordinary / small",
   "img": "p02.jpg",
   "w": 240,
   "h": 300,
   "withCount": 1,
   "members": [
    {
     "p": "p02",
     "note": null,
     "photo": "p02.jpg"
    }
   ]
  }
 ],
 "manual": [
  {
   "a": "p22",
   "b": "p23",
   "why": "Courier confirmed she collects parcels for Haddad's office.",
   "by": "Morgan Hale",
   "date": "2026-11-28"
  },
  {
   "a": "p01",
   "b": "p37",
   "why": "Siblings, per HR record.",
   "by": "Morgan Hale",
   "date": "2026-11-28"
  },
  {
   "a": "p24",
   "b": "p05",
   "why": "Share the night patrol rota.",
   "by": "Morgan Hale",
   "date": "2026-11-28"
  }
 ],
 "accounts": [
  {
   "user": "morgan.hale",
   "name": "Morgan Hale",
   "role": "Administrator"
  },
  {
   "user": "daniel.osei",
   "name": "Daniel Osei",
   "role": "Operator"
  },
  {
   "user": "ruth.keller",
   "name": "Ruth Keller",
   "role": "Custodian"
  },
  {
   "user": "tom.aldana",
   "name": "Tom Aldana",
   "role": "Technician",
   "mustChange": true
  },
  {
   "user": "priya.nair",
   "name": "Priya Nair",
   "role": "Viewer",
   "mustChange": true
  }
 ],
 "today": "2026-11-29"
};
