# OpenCore Update Check

Before an OpenCore update: compares your config.plist with the new Sample.plist, lists what is new, gone or changed, and can add the new settings to a copy.

**Created and owned by Shoukhin.** Python 3.10 or later, standard library only. Part of the [Hackintosh Guide](https://github.com/Shoukhin777/hackintosh-guide).

OpenCore adds, removes and renames settings between versions. A config from last year then gives errors, or the PC does not start. This tool shows the difference before you restart.

## Use it

    python tool.py EFI/OC/config.plist OpenCore-new/Docs/Sample.plist

Write an updated copy, and also leave out what the new version no longer knows:

    python tool.py config.plist Sample.plist -o new-config.plist --remove-old

Your own file is never changed, and an existing file is never overwritten. Your values, device properties and boot arguments stay as they are.

## Example

    $ python tool.py examples/my-config.plist examples/new-sample.plist

    New settings. Your config does not have them yet:
      Booter > Quirks > ResizeAppleGpuBars = -1
      Misc > Security > SecureBootModel = 'Default'

    No longer used. OpenCore will complain about them:
      Misc > Boot > ConsoleMode (yours: 'Max')
      UEFI > Quirks > RequestBootVarRouting (yours: true)

    Another type of value is expected. Change these by hand:
      UEFI > Drivers > 0: String now, Dictionary needed
      UEFI > Drivers > 1: String now, Dictionary needed

## Does it work with real files?

Tested with the sample files of OpenCore 1.0.5 and 1.0.8. The validator of OpenCore 1.0.8 found 50 problems in the old file and none in the updated copy. Always run `ocvalidate` yourself before you use the new config.

## Limits

It compares the form of the file, not your values. Values of the wrong type are reported and left for you to change. New settings get the value of the sample file, so read the release notes too. XML comments are lost in the copy.

Apple allows macOS only on its own computers. Read the [notes about the license](https://github.com/Shoukhin777/hackintosh-guide/blob/main/docs/01-before-you-start.md#is-it-allowed) first.

## Tests

    python -m unittest -v

The tests run on Linux and Windows with Python 3.10 and 3.13.

## License

MIT. Apple, Mac and macOS are trademarks of Apple Inc. This project has nothing to do with Apple.
