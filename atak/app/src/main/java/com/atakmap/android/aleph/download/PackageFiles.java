package com.atakmap.android.aleph.download;

import java.io.File;
import java.io.IOException;
import java.util.regex.Pattern;

/**
 * Where a downloaded package goes. The filename comes from the server's job record, so it is
 * reduced to a plain basename, checked against an allowlist, and the resolved path is checked
 * to stay inside the download directory before anything is written.
 */
public final class PackageFiles {

    /** What the service produces (jobs.slug + ".zip"), with a little slack: no separators, no leading dot. */
    private static final Pattern SAFE = Pattern.compile("^[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}\\.zip$");
    private static final Pattern UNSAFE_ID_CHARS = Pattern.compile("[^A-Za-z0-9_-]");

    private PackageFiles() {
    }

    /** A safe file name for the package: the server's basename if it passes, else one built from the job id. */
    public static String safeName(String serverName, String jobId) {
        String name = serverName == null ? "" : serverName;
        name = name.substring(Math.max(name.lastIndexOf('/'), name.lastIndexOf('\\')) + 1);
        if (SAFE.matcher(name).matches() && !name.contains("..")) return name;
        String id = UNSAFE_ID_CHARS.matcher(jobId == null ? "" : jobId).replaceAll("");
        if (id.length() > 40) id = id.substring(0, 40);
        return "aleph-" + (id.isEmpty() ? "package" : id) + ".zip";
    }

    /** {@code dir/name}, refusing any result whose canonical path is not directly inside {@code dir}. */
    public static File inside(File dir, String name) throws IOException {
        File base = dir.getCanonicalFile();
        File file = new File(base, name).getCanonicalFile();
        if (!base.equals(file.getParentFile())) throw new IOException("Refusing to write outside " + base + ": " + name);
        return file;
    }
}
