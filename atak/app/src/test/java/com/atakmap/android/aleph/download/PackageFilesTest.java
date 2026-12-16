package com.atakmap.android.aleph.download;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.fail;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.io.IOException;

public class PackageFilesTest {

    @Rule
    public TemporaryFolder tmp = new TemporaryFolder();

    @Test
    public void keepsTheServiceNames() {
        assertEquals("Lake-Springfield-test.zip", PackageFiles.safeName("Lake-Springfield-test.zip", "j0123456789ab"));
        assertEquals("aleph-20260101-012345.zip", PackageFiles.safeName("aleph-20260101-012345.zip", "j0123456789ab"));
    }

    @Test
    public void reducesHostileNamesToASafeBasename() {
        assertEquals("evil.zip", PackageFiles.safeName("../../evil.zip", "j1"));
        assertEquals("evil.zip", PackageFiles.safeName("..\\..\\evil.zip", "j1"));
        assertEquals("evil.zip", PackageFiles.safeName("/sdcard/atak/evil.zip", "j1"));
        for (String bad : new String[] {null, "", "..", ".zip", ".hidden.zip", "a..zip", "plugin.apk", "a b.zip",
                "a.zip\u0000.apk", "a.zip/", "x".repeat(200) + ".zip"}) {
            assertEquals(bad, "aleph-j0123456789ab.zip", PackageFiles.safeName(bad, "j0123456789ab"));
        }
        assertEquals("aleph-j1.zip", PackageFiles.safeName("../", "j1/../"));
        assertEquals("aleph-package.zip", PackageFiles.safeName(null, "../"));
    }

    @Test
    public void pathsStayInsideTheDownloadDir() throws IOException {
        File dir = tmp.newFolder("aleph");
        assertEquals(new File(dir, "a.zip").getCanonicalFile(), PackageFiles.inside(dir, "a.zip"));
        for (String bad : new String[] {"../a.zip", "sub/a.zip", "..", "."}) {
            try {
                PackageFiles.inside(dir, bad);
                fail(bad);
            } catch (IOException expected) {
                // refused
            }
        }
    }
}
