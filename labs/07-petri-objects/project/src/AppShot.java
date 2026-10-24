import javax.swing.AbstractButton;
import javax.swing.Action;
import java.awt.Component;
import java.awt.Container;
import java.awt.EventQueue;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;
import javax.swing.JRootPane;
import javax.swing.JSplitPane;
import javax.swing.JTextArea;
import javax.swing.JTextField;
import ua.stetsenkoinna.graphnet.GraphPetriNet;
import ua.stetsenkoinna.graphpresentation.PetriNetsFrame;
import ua.stetsenkoinna.graphpresentation.PetriNetsPanel;
import ua.stetsenkoinna.graphpresentation.SetTransition;
import ua.stetsenkoinna.graphpresentation.theme.ThemeManager;
import ua.stetsenkoinna.utils.MessageHelper;

/**
 * Знімок вікна PetriObjModelPaint з відкритою мережею.
 * Аргументи: файл .pnml, час моделювання, режим, параметр режиму, вихідний .png[, масштаб[, висота вікна]].
 * Режими: net – лише мережа; run – повний прогін, у бічній панелі статистика;
 * anim – анімація протягом заданої кількості секунд, потім пауза;
 * panel – лише полотно з мережею, обрізане до її меж (для рисунків мереж);
 * dialog – вікно параметрів переходу з номером, заданим параметром режиму.
 * Поруч із .png пишеться .txt з протоколом і статистикою бічної панелі.
 */
public class AppShot {
    static final int W = 1600;

    public static void main(String[] args) throws Exception {
        File file = new File(args[0]).getAbsoluteFile();
        String time = args[1], mode = args[2];
        double param = Double.parseDouble(args[3]);
        Path png = Path.of(args[4]).toAbsolutePath();
        int height = args.length > 6 ? Integer.parseInt(args[6]) : 960;
        PetriNetsFrame[] holder = new PetriNetsFrame[1];

        EventQueue.invokeAndWait(() -> {
            ThemeManager.applySavedMode();
            PetriNetsFrame frame = new PetriNetsFrame();
            holder[0] = frame;
            MessageHelper.setDefaultParent(frame);
            frame.setBounds(0, 30, W, height);
            frame.setVisible(true);
            frame.openProjectFile(file);
        });
        // застосунок після відкриття файлу розгортає вікно на весь екран
        Thread.sleep(400);
        EventQueue.invokeAndWait(() -> {
            holder[0].setExtendedState(java.awt.Frame.NORMAL);
            holder[0].setBounds(0, 30, W, height);
            holder[0].validate();
        });
        PetriNetsFrame frame = holder[0];
        Thread.sleep(800);
        EventQueue.invokeAndWait(() -> {
            PetriNetsPanel panel = frame.getPetriNetsPanel();
            panel.selectAll();
            panel.moveSelectionBy(40, 10);
            if (args.length > 5) setScale(panel, Double.parseDouble(args[5]));
            call(panel, "clearSelectionState");
            call(panel, "setDefaultColorGraphElements");
            field(frame, "timeModelingTextField", JTextField.class).setText(time);
            click(frame, "abstract");
            if (!mode.equals("net")) {
                frame.setSidebarCollapsed(false);
                JSplitPane main = field(frame, "mainSplitPane", JSplitPane.class);
                main.setDividerLocation(W - 470);
            }
            panel.repaint();
        });
        Thread.sleep(600);

        JTextArea stats = field(frame, "statisticsTextArea", JTextArea.class);
        JTextArea protocol = field(frame, "protocolTextArea", JTextArea.class);
        if (mode.equals("run")) {
            EventQueue.invokeAndWait(frame::runNet);
            waitStable(stats, 120_000);
        } else if (mode.equals("anim")) {
            click(frame, "Max");
            EventQueue.invokeAndWait(() -> press(frame, frame.playPauseAction));
            Thread.sleep((long) (param * 1000));
            EventQueue.invokeAndWait(() -> press(frame, frame.playPauseAction));
            Thread.sleep(800);
        }
        EventQueue.invokeAndWait(() -> {
            stats.setCaretPosition(0);
            frame.toFront();
            frame.repaint();
        });
        Thread.sleep(700);

        String base = png.toString().replaceAll("\\.png$", "");
        Files.writeString(Path.of(base + ".txt"),
                "=== protocol (початок)\n" + head(protocol.getText()) + "\n=== statistics\n" + stats.getText());
        if (mode.equals("dialog")) {
            EventQueue.invokeAndWait(() -> {
                PetriNetsPanel panel = frame.getPetriNetsPanel();
                GraphPetriNet graph = field(panel, "graphNet", GraphPetriNet.class);
                SetTransition dialog = new SetTransition(panel);
                dialog.setInfo(graph.getGraphPetriTransitionList().get((int) param));
                dialog.setLocationRelativeTo(frame);
                dialog.setVisible(true);
            });
            Thread.sleep(800);
            EventQueue.invokeAndWait(() -> {
                for (java.awt.Window w : java.awt.Window.getWindows()) {
                    if (w instanceof SetTransition d && d.isVisible()) writeRoot(d.getRootPane(), png);
                }
            });
            System.exit(0);
        }
        if (mode.equals("panel")) {
            EventQueue.invokeAndWait(() -> writePanel(frame.getPetriNetsPanel(), png));
            System.exit(0);
        }
        // вміст вікна малюється в зображення самим Swing, тож у знімок не потрапляє нічого,
        // що лежить поверх вікна на екрані
        EventQueue.invokeAndWait(() -> writeRoot(frame.getRootPane(), png));
        System.exit(0);
    }

    static String head(String text) {
        return text.length() > 20_000 ? text.substring(0, 20_000) : text;
    }

    static void writeRoot(JRootPane root, Path png) {
        BufferedImage img = new BufferedImage(
                root.getWidth() * 2, root.getHeight() * 2, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        g.scale(2, 2);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        root.printAll(g);
        g.dispose();
        try {
            ImageIO.write(img, "png", png.toFile());
        } catch (java.io.IOException e) {
            throw new IllegalStateException(e);
        }
    }

    static void writePanel(PetriNetsPanel panel, Path png) {
        int w = 3200, h = 1800;
        BufferedImage img = new BufferedImage(w * 2, h * 2, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        g.setColor(java.awt.Color.WHITE);
        g.fillRect(0, 0, w * 2, h * 2);
        g.scale(2, 2);
        g.setClip(0, 0, w, h);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        panel.printAll(g);
        g.dispose();
        int x0 = img.getWidth(), y0 = img.getHeight(), x1 = 0, y1 = 0;
        for (int y = 0; y < img.getHeight(); y++) {
            for (int x = 0; x < img.getWidth(); x++) {
                if ((img.getRGB(x, y) & 0xFFFFFF) < 0xF0F0F0) {
                    x0 = Math.min(x0, x);
                    y0 = Math.min(y0, y);
                    x1 = Math.max(x1, x);
                    y1 = Math.max(y1, y);
                }
            }
        }
        int m = 40;
        x0 = Math.max(0, x0 - m);
        y0 = Math.max(0, y0 - m);
        x1 = Math.min(img.getWidth() - 1, x1 + m);
        y1 = Math.min(img.getHeight() - 1, y1 + m);
        try {
            ImageIO.write(img.getSubimage(x0, y0, x1 - x0 + 1, y1 - y0 + 1), "png", png.toFile());
        } catch (java.io.IOException e) {
            throw new IllegalStateException(e);
        }
    }

    static void waitStable(JTextArea area, long limit) throws InterruptedException {
        long start = System.currentTimeMillis();
        int last = -1, same = 0;
        while (System.currentTimeMillis() - start < limit) {
            Thread.sleep(250);
            int n = area.getText().length();
            same = (n > 0 && n == last) ? same + 1 : 0;
            if (same >= 6) return;
            last = n;
        }
    }

    static void press(Container root, Action action) {
        for (Component c : root.getComponents()) {
            if (c instanceof AbstractButton b && b.getAction() == action) {
                b.doClick();
                return;
            }
            if (c instanceof Container inner) press(inner, action);
        }
    }

    static void click(Container root, String text) {
        for (Component c : root.getComponents()) {
            if (c instanceof AbstractButton b && text.equals(b.getText())) {
                b.doClick();
                return;
            }
            if (c instanceof Container inner) click(inner, text);
        }
    }

    static <T> T field(Object o, String name, Class<T> type) {
        try {
            Field f = o.getClass().getDeclaredField(name);
            f.setAccessible(true);
            return type.cast(f.get(o));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    static void setScale(PetriNetsPanel panel, double scale) {
        try {
            Field f = PetriNetsPanel.class.getDeclaredField("scale");
            f.setAccessible(true);
            f.setDouble(panel, scale);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    static void call(Object o, String name) {
        try {
            Method m = o.getClass().getDeclaredMethod(name);
            m.setAccessible(true);
            m.invoke(o);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }
}
