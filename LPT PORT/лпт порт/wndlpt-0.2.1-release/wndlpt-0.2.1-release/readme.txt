##### Author #####

Copyright (C) 2008-2009 mavjuz
mailto: mavius@yandex.ru
http://mavius.narod.ru
http://wndlpt.sourceforge.net/
http://www.codeplex.com/wndlpt


##### Content #####

Licenses:

\license\mavlpt\copyright.txt
\license\winring\copyright.txt

Programs:

	WndLpt		wndlpt.exe	
	WndLptx64	wndlptx64.exe	
	LptPort		lptport.exe
	LptPortx64	lptportx64.exe

Third party tools, used by Wndlpt's and LptPort's:

	inpout32.dll	// Used if windows_major_version < 6
	winring0.dll	// Used if windows_major_version >= 6, or inpout32 not found
	winring0.sys	// Used by winring0.dll with NT-based OS
	winring0.vxd	// Used by winring0.dll with WIN32 OS
	winring0x64.dll	// Used if windows_major_version >= 6 on x64 platform
	winring0x64.sys	// Used by winring0.dll or winring0x64.dll on x64 platform

##### Description #####

WndLpt:
	Managing for 12 LPT port's out pins in strong sequence according
	 to special script.
	WndLpt regular sets 12 output pins of LPT port according to special
	 script (out state = function of time). Supported methods: set,
	 clear, invert state of several pins, shift left/right, wait for
	 specified time interval; cycles, subprograms… It’s useful, for
	 example, to automatic (background) managing of luminodiodes or
	 relays, directly connected to LPT pins.

LptPort:
	Interactive managing for 12 LPT port’s out pins with keyboard.

\scripts\

	Examples of scripts. Drag-n-Drop its to WndLpt (one by one).


##### Fast start #####

WndLpt:

 1. Run WndLpt.

 2. Drag-n-Drop script file to WndLpt's window.

 3. Enjoy.


LptPort:

 1. Run LptPort.

