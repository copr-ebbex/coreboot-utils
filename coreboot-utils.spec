Name:           coreboot-utils
Version:        26.09
Release:        1%{?dist}
Summary:        Various utilities from coreboot project

# SPDX of the tools actually shipped, from their in-tree SPDX headers (checked
# with licensecheck): most are GPL-2.0-only or -or-later; cbfstool and the
# commonlib/vboot headers add BSD-3-Clause and BSD-2-Clause plus one
# LGPL-2.1-or-later file; me_cleaner is GPL-3.0-or-later.
License:        GPL-2.0-only AND GPL-2.0-or-later AND GPL-3.0-or-later AND LGPL-2.1-or-later AND BSD-2-Clause AND BSD-3-Clause
URL:            https://www.coreboot.org/
Source0:        https://www.coreboot.org/releases/coreboot-%{version}.tar.xz
Source1:        https://www.coreboot.org/releases/coreboot-%{version}.tar.xz.sig
# coreboot release signing key, Martin Roth <martin@coreboot.org>
# fpr 574C E6F6 855C FDEB 7D36  8E9D 1979 6C2B 3E4F 7DF7
Source2:        coreboot-release-key.gpg

BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  pciutils-devel
BuildRequires:  zlib-devel
BuildRequires:  openssl-devel
# to verify the upstream release signature in %%prep
BuildRequires:  gnupg2

# me_cleaner is a Python script
Requires:       python3

%description
coreboot is a Free Software project aimed at replacing the proprietary BIOS
(firmware) found in most computers. This package contains various utilities
used to develop and configure systems with coreboot.

%package devel
Summary: Headers for coreboot
Requires: %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers used by projects using coreboot.

%prep
%{gpgverify} --keyring='%{SOURCE2}' --signature='%{SOURCE1}' --data='%{SOURCE0}'
%autosetup -p1 -n coreboot-%{version}


%build
%set_build_flags
%make_build -C util/cbmem CFLAGS="%{optflags}"
%make_build -C util/ifdtool CFLAGS="%{optflags}"
# cbfstool builds a bundled vboot host lib via a sub-make that does
# "unset CFLAGS" and relies on its own CFLAGS, which add -D_GNU_SOURCE. A
# command-line CFLAGS override would propagate and clobber those, dropping
# -D_GNU_SOURCE and breaking cgpt's use of O_LARGEFILE. So pass the build
# flags through the environment, set above, not as a make override.
%make_build -C util/cbfstool
# amdfwtool compiles with its own AMDFWTOOLCFLAGS (ignoring CFLAGS) but links
# with the environment's PIE-forcing LDFLAGS. Inject the build flags through
# CC/HOSTCC, which both its compile and link rules honour, so the objects are
# built -fPIE and match the link.
%make_build -C util/amdfwtool CC="%{__cc} %{optflags}"
# Each tool's Makefile builds its own CFLAGS (adding the commonlib -I include
# paths). A command-line CFLAGS override replaces those and loses the includes,
# and for tools that set CFLAGS with a plain "=" it is ignored entirely, leaving
# non-PIE objects that then clash with the PIE-forcing link flags. So: for tools
# that use "CFLAGS ?=" plus "+=" includes, take the flags from the environment
# set above; for the rest, inject the flags through CC so every object is built
# -fPIE without disturbing the Makefile's own includes.
%make_build -C util/intelvbttool
%make_build -C util/inteltool
%make_build -C util/ectool CC="%{__cc} %{optflags}"
%make_build -C util/superiotool CC="%{__cc} %{optflags}"
%make_build -C util/nvramtool CC="%{__cc} %{optflags}"
# intelmetool's commonlib include lives only in its "CFLAGS ?=" default, which
# the exported env CFLAGS defeats, so restate it; use an absolute path (cwd is
# the source root here) rather than a build-dir-relative one.
%make_build -C util/intelmetool CC="%{__cc} %{optflags} -I$(pwd)/src/commonlib/bsd/include"
(cd util/msrtool && %configure && %make_build)


%install
# Headers consumed by downstreams such as fwupd
install -d %{buildroot}%{_includedir}/coreboot/commonlib
install -pm644 src/commonlib/include/commonlib/*.h %{buildroot}%{_includedir}/coreboot/commonlib

# Tools with an install target
make -C util/cbfstool install DESTDIR=%{buildroot} BINDIR=%{_bindir}
make -C util/ifdtool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/cbmem install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/intelvbttool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/ectool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/superiotool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/nvramtool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/inteltool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/intelmetool install DESTDIR=%{buildroot} PREFIX=%{_prefix}
make -C util/msrtool install DESTDIR=%{buildroot} PREFIX=%{_prefix}

# amdfwtool/amdfwread have no install target
install -d %{buildroot}%{_bindir}
install -pm755 util/amdfwtool/amdfwtool util/amdfwtool/amdfwread %{buildroot}%{_bindir}

# me_cleaner is a plain Python script
sed -e '1s|^#!.*|#!%{__python3}|' util/me_cleaner/me_cleaner.py > me_cleaner
install -pm755 me_cleaner %{buildroot}%{_bindir}/me_cleaner
install -d %{buildroot}%{_mandir}/man1
install -pm644 util/me_cleaner/man/me_cleaner.1 %{buildroot}%{_mandir}/man1/

# Several tools install themselves under a literal sbin via their own install
# targets. Fedora has merged /usr/sbin into /usr/bin, so relocate them.
if [ -d %{buildroot}%{_prefix}/sbin ]; then
    mv %{buildroot}%{_prefix}/sbin/* %{buildroot}%{_bindir}/
    rmdir %{buildroot}%{_prefix}/sbin
fi

# Documentation gathered into the build root top level
install -pm644 util/superiotool/README README.superiotool
install -pm644 util/superiotool/COPYING COPYING.superiotool
install -pm644 util/nvramtool/README README.nvramtool
install -pm644 util/nvramtool/COPYING COPYING.nvramtool
install -pm644 util/nvramtool/DISCLAIMER DISCLAIMER.nvramtool
install -pm644 util/msrtool/COPYING COPYING.msrtool


%files
%license COPYING
%license COPYING.superiotool COPYING.nvramtool COPYING.msrtool
%doc README.superiotool
%doc README.nvramtool DISCLAIMER.nvramtool
%{_bindir}/*
%{_mandir}/man1/*
%{_mandir}/man8/*

%files devel
%{_includedir}/coreboot/commonlib/*.h

%changelog
* Sat Dec 19 2026 Erik Berg <fedora@slipsprogrammor.no> - 26.09-1
- Revive the package (retired from Fedora since F33) and update to the
  coreboot 26.09 release
- Drop romcc and viatool (removed upstream) and the obsolete 2020
  msrtool/cbfstool build patches (fixed upstream)
- Verify the upstream release signature with %%gpgverify
- License reflects the SPDX headers of the tools actually shipped
- Install me_cleaner as a python3 script; relocate sbin tools to bindir

* Sat Aug 01 2020 Fedora Release Engineering <releng@fedoraproject.org> - 4.11-4
- Second attempt - Rebuilt for
  https://fedoraproject.org/wiki/Fedora_33_Mass_Rebuild

* Mon Jul 27 2020 Fedora Release Engineering <releng@fedoraproject.org> - 4.11-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_33_Mass_Rebuild

* Tue May 26 2020 Miro Hrončok <mhroncok@redhat.com> - 4.11-2
- Rebuilt for Python 3.9

* Fri Feb 28 2020 Peter Lemenkov <lemenkov@gmail.com> - 4.11-1
- Update to the 4.11 release

* Tue Jan 28 2020 Fedora Release Engineering <releng@fedoraproject.org> - 4.10-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_32_Mass_Rebuild

* Tue Oct 01 2019 Richard Hughes <richard@hughsie.com> - 4.10-1
- Update to the 4.10 release

* Tue Sep 10 2019 Richard Hughes <richard@hughsie.com> - 4.9-1
- Update to the 4.9 release

* Tue Sep 10 2019 Richard Hughes <richard@hughsie.com> - 4.8-7
- Include the commonlib headers needed by fwupd

* Mon Aug 19 2019 Miro Hrončok <mhroncok@redhat.com> - 4.8-6
- Rebuilt for Python 3.8

* Wed Jul 24 2019 Fedora Release Engineering <releng@fedoraproject.org> - 4.8-5
- Rebuilt for https://fedoraproject.org/wiki/Fedora_31_Mass_Rebuild

* Thu Jan 31 2019 Fedora Release Engineering <releng@fedoraproject.org> - 4.8-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_30_Mass_Rebuild

* Thu Jul 12 2018 Fedora Release Engineering <releng@fedoraproject.org> - 4.8-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_29_Mass_Rebuild

* Tue Jun 19 2018 Miro Hrončok <mhroncok@redhat.com> - 4.8-2
- Rebuilt for Python 3.7

* Wed May 16 2018 Lubomir Rintel <lkundrak@v3.sk> - 4.8-1
- Update to the 4.8 release

* Wed Feb 07 2018 Fedora Release Engineering <releng@fedoraproject.org> - 4.6-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_28_Mass_Rebuild

* Wed Aug 02 2017 Fedora Release Engineering <releng@fedoraproject.org> - 4.6-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_27_Binutils_Mass_Rebuild

* Wed Jul 26 2017 Fedora Release Engineering <releng@fedoraproject.org> - 4.6-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_27_Mass_Rebuild

* Tue Jul 25 2017 Peter Lemenkov <lemenkov@gmail.com> - 4.6-1
- Update to the 4.6 release

* Fri Feb 10 2017 Fedora Release Engineering <releng@fedoraproject.org> - 4.5-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_26_Mass_Rebuild

* Thu Dec 15 2016 Lubomir Rintel <lkundrak@v3.sk> - 4.5-2
- Fix power64 build

* Thu Dec 15 2016 Lubomir Rintel <lkundrak@v3.sk> - 4.5-1
- Update to the 4.5 release

* Wed Feb 03 2016 Fedora Release Engineering <releng@fedoraproject.org> - 4.2-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_24_Mass_Rebuild

* Mon Jan 11 2016 Lubomir Rintel <lkundrak@v3.sk> - 4.2-1
- Update to the 4.2 release

* Wed Jun 17 2015 Fedora Release Engineering <rel-eng@lists.fedoraproject.org> - 4.0-7.20150109git78c5d58
- Rebuilt for https://fedoraproject.org/wiki/Fedora_23_Mass_Rebuild

* Sat Jan 10 2015 Lubomir Rintel <lkundrak@v3.sk> - 4.0-6.20150109git78c5d58
- Update to a Git snapshot
- Add many new tools

* Sat Aug 16 2014 Fedora Release Engineering <rel-eng@lists.fedoraproject.org> - 4.0-5
- Rebuilt for https://fedoraproject.org/wiki/Fedora_21_22_Mass_Rebuild

* Sat Jun 07 2014 Fedora Release Engineering <rel-eng@lists.fedoraproject.org> - 4.0-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_21_Mass_Rebuild

* Tue Jan 28 2014 Lubomir Rintel <lkundrak@v3.sk> - 4.0-3
- Patch around wrong addresses in licenses and bad permissions

* Mon Jan 27 2014 Lubomir Rintel <lkundrak@v3.sk> - 4.0-2
- Adjust comment on generating source tree
- Fix executable modes
- Fix superio provide versioning

* Sat Jan 25 2014 Lubomir Rintel <lkundrak@v3.sk> - 4.0-1
- Initial packaging
