import usb.core, usb.util, usb.backend.libusb1, time

FLDIR = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1'
b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'\libusb-1.0.dll')
d = usb.core.find(idVendor=0x18D1, idProduct=0xD00D, backend=b)
if d is None:
    raise SystemExit('D00D not found')
print('found', hex(d.idProduct), d.bus, d.address)
for cfg in d:
    for intf in cfg:
        try:
            if d.is_kernel_driver_active(intf.bInterfaceNumber):
                d.detach_kernel_driver(intf.bInterfaceNumber)
        except Exception as e:
            print('detach', e)
        try:
            d.set_configuration()
        except Exception:
            pass
        for ep in intf:
            if usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK:
                addr = ep.bEndpointAddress
                try:
                    d.clear_halt(addr)
                    print('clear_halt', hex(addr), 'OK')
                except Exception as e:
                    print('clear_halt', hex(addr), e)
d.reset()
time.sleep(1)
try:
    d.write(0x01, b'getvar:product', timeout=5000)
    print('reply', d.read(0x81, 64, timeout=5000).tobytes())
except Exception as e:
    print('still wedged:', e)
