package medibook;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/** Reads config.properties once. Every URL and the team number come from here. */
public class Config {

    private static final Properties props = new Properties();

    static {
        try (InputStream in = Config.class.getClassLoader().getResourceAsStream("config.properties")) {
            if (in == null) {
                throw new IllegalStateException("config.properties not found in src/main/resources");
            }
            props.load(in);
        } catch (IOException e) {
            throw new IllegalStateException("Cannot read config.properties", e);
        }
    }

    public static String get(String key) {
        return props.getProperty(key);
    }

    public static int teamNumber() {
        return Integer.parseInt(get("team.number"));
    }
}
