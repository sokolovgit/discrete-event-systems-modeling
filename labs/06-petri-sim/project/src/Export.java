import java.awt.EventQueue;
import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.swing.JTextArea;
import javax.swing.JTextField;
import ua.stetsenkoinna.graphpresentation.PetriNetsFrame;
import ua.stetsenkoinna.graphpresentation.PetriNetsPanel;
import ua.stetsenkoinna.graphpresentation.theme.ThemeManager;
import ua.stetsenkoinna.utils.MessageHelper;

/**
 * Збереження мережі засобами PetriObjModelPaint: пункт меню «Save PNML» і «Save net as method».
 * Аргументи: вхідний .pnml, назва мережі, вихідний .pnml, вихідний .txt з java-методом.
 */
public class Export {
    public static void main(String[] args) throws Exception {
        File in = new File(args[0]).getAbsoluteFile();
        String name = args[1];
        File pnml = new File(args[2]).getAbsoluteFile();
        Path txt = Path.of(args[3]).toAbsolutePath();
        PetriNetsFrame[] holder = new PetriNetsFrame[1];
        EventQueue.invokeAndWait(() -> {
            ThemeManager.applySavedMode();
            PetriNetsFrame frame = new PetriNetsFrame();
            holder[0] = frame;
            MessageHelper.setDefaultParent(frame);
            frame.setBounds(0, 30, 1600, 960);
            frame.setVisible(true);
            frame.openProjectFile(in);
        });
        Thread.sleep(1200);
        PetriNetsFrame frame = holder[0];
        String[] code = new String[1];
        EventQueue.invokeAndWait(() -> {
            PetriNetsPanel panel = frame.getPetriNetsPanel();
            // як в OpenNet: редактор притискає мережу до краю полотна
            panel.selectAll();
            panel.moveSelectionBy(60, 10);
            call(panel, "clearSelectionState", new Class<?>[0]);
            call(panel, "setDefaultColorGraphElements", new Class<?>[0]);
            field(frame, "netNameTextField", JTextField.class).setText(name);
            JTextArea area = field(frame, "statisticsTextArea", JTextArea.class);
            call(frame, "saveNetAsMethodMenuItemActionPerformed",
                    new Class<?>[] {java.awt.event.ActionEvent.class}, (Object) null);
            code[0] = area.getText();
            call(frame, "writePnml", new Class<?>[] {File.class}, pnml);
        });
        Files.writeString(txt, code[0]);
        System.exit(0);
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

    static void call(Object o, String name, Class<?>[] types, Object... args) {
        try {
            Method m = o.getClass().getDeclaredMethod(name, types);
            m.setAccessible(true);
            m.invoke(o, args);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }
}
