import javax.swing.*;
import java.awt.*;
import java.awt.event.*;
import java.awt.geom.*;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import javax.imageio.ImageIO;

public class OhmyGoodnessGame {
    // -----------------------------
    // Game Constants
    // -----------------------------
    private static final int WIDTH = 1024;
    private static final int HEIGHT = 720;
    private static final int FPS = 60;

    private static final double PLAYER_SPEED = 170.0;
    private static final double RUN_MULTIPLIER = 1.6;
    private static final int SMALL_VISION = 140;
    private static final Color BACKGROUND_COLOR = new Color(5, 5, 10);

    private static final double MONSTER_LIFESPAN_MIN = 10.0;
    private static final double MONSTER_LIFESPAN_MAX = 30.0;
    private static final double MONSTER_ATTACK_RANGE = 20.0;

    private static final String ASSET_DIR = "assets";
    private static final String PLAYER_ASSET = ASSET_DIR + File.separator + "player.png";
    private static final String MONSTER_BRUTE = ASSET_DIR + File.separator + "monster_brute.png";
    private static final String MONSTER_SEEKER = ASSET_DIR + File.separator + "monster_seeker.png";
    private static final String MONSTER_LURKER = ASSET_DIR + File.separator + "monster_lurker.png";
    private static final String ITEM_SWORD = ASSET_DIR + File.separator + "item_sword.png";
    private static final String ITEM_SMOKE = ASSET_DIR + File.separator + "item_smoke.png";
    private static final String ITEM_FOOD = ASSET_DIR + File.separator + "item_food.png";
    private static final String ITEM_ARMOR = ASSET_DIR + File.separator + "item_armor.png";
    private static final String OBSTACLE_BUSH = ASSET_DIR + File.separator + "obstacle_bush.png";
    private static final String OBSTACLE_BOX = ASSET_DIR + File.separator + "obstacle_box.png";

    private static final double ITEM_SPAWN_MIN = 8.0;
    private static final double ITEM_SPAWN_MAX = 14.0;
    private static final double ITEM_LIFETIME = 12.0;

    private static final double OBSTACLE_SPAWN_MIN = 6.0;
    private static final double OBSTACLE_SPAWN_MAX = 9.0;
    private static final double OBSTACLE_LIFETIME_MIN = 7.0;
    private static final double OBSTACLE_LIFETIME_MAX = 12.0;

    private static final double FREEZE_DURATION = 2.5;
    private static final double FREEZE_COOLDOWN = 8.0;

    private static final double SWORD_DURATION = 6.0;
    private static final double SMOKE_DURATION = 6.0;
    private static final double LURE_DURATION = 6.0;

    private static final Color PLAYER_COLOR = new Color(100, 200, 255);
    private static final Color PLAYER_FACING_COLOR = new Color(255, 255, 180);
    private static final Color MONSTER_COLOR = new Color(200, 50, 50);

    private static final Random RNG = new Random();

    // -----------------------------
    // Command State
    // -----------------------------
    private static class CommandState {
        boolean moveUp;
        boolean moveDown;
        boolean moveLeft;
        boolean moveRight;
        boolean run;
        boolean hide;
        boolean useItem;
        boolean freeze;
        boolean turnAroundRequested;

        void clearOneShots() {
            useItem = false;
            freeze = false;
            turnAroundRequested = false;
        }
    }

    // -----------------------------
    // Data Objects
    // -----------------------------
    private static class ItemPickup {
        String kind;
        Rectangle2D.Double rect;
        double ttl;

        ItemPickup(String kind, Rectangle2D.Double rect, double ttl) {
            this.kind = kind;
            this.rect = rect;
            this.ttl = ttl;
        }
    }

    private static class Obstacle {
        String kind;
        Rectangle2D.Double rect;
        double ttl;

        Obstacle(String kind, Rectangle2D.Double rect, double ttl) {
            this.kind = kind;
            this.rect = rect;
            this.ttl = ttl;
        }
    }

    private static class Particle {
        double x;
        double y;
        double vx;
        double vy;
        double radius;
        double life;
        Color color;

        Particle(double x, double y, double vx, double vy, double radius, double life, Color color) {
            this.x = x;
            this.y = y;
            this.vx = vx;
            this.vy = vy;
            this.radius = radius;
            this.life = life;
            this.color = color;
        }
    }

    private static class IntroParticle {
        double x;
        double y;
        double vx;
        double vy;
        double life;
        double maxLife;

        IntroParticle(double x, double y, double vx, double vy, double life) {
            this.x = x;
            this.y = y;
            this.vx = vx;
            this.vy = vy;
            this.life = life;
            this.maxLife = life;
        }
    }

    // -----------------------------
    // Player
    // -----------------------------
    private static class Player {
        int size;
        Rectangle2D.Double rect;
        double facingX = 0.0;
        double facingY = -1.0;
        boolean isHidden;
        int armorHits;
        double smokeTimer;
        double swordTimer;
        Rectangle2D.Double lureRect;
        double lureTimer;

        Player(double x, double y, int size) {
            this.size = size;
            this.rect = new Rectangle2D.Double(0, 0, size, size);
            this.rect.x = x - size / 2.0;
            this.rect.y = y - size / 2.0;
        }

        boolean update(double dt, CommandState commands) {
            double dx = 0.0;
            double dy = 0.0;
            if (commands.moveUp) {
                dy -= 1.0;
            }
            if (commands.moveDown) {
                dy += 1.0;
            }
            if (commands.moveLeft) {
                dx -= 1.0;
            }
            if (commands.moveRight) {
                dx += 1.0;
            }

            boolean moved = false;
            if (dx != 0.0 || dy != 0.0) {
                double len = Math.sqrt(dx * dx + dy * dy);
                dx /= len;
                dy /= len;
                facingX = dx;
                facingY = dy;
                double speed = PLAYER_SPEED * (commands.run ? RUN_MULTIPLIER : 1.0);
                rect.x += dx * speed * dt;
                rect.y += dy * speed * dt;
                moved = true;
            }

            rect.x = Math.max(0, Math.min(rect.x, WIDTH - rect.width));
            rect.y = Math.max(0, Math.min(rect.y, HEIGHT - rect.height));

            if (commands.turnAroundRequested) {
                facingX *= -1.0;
                facingY *= -1.0;
            }

            if (smokeTimer > 0) {
                smokeTimer = Math.max(0, smokeTimer - dt);
            }
            if (swordTimer > 0) {
                swordTimer = Math.max(0, swordTimer - dt);
            }
            if (lureTimer > 0) {
                lureTimer = Math.max(0, lureTimer - dt);
                if (lureTimer <= 0) {
                    lureRect = null;
                }
            }
            return moved;
        }

        void draw(Graphics2D g2, BufferedImage sprite) {
            g2.setColor(new Color(0, 0, 0, 90));
            double shadowW = size * 1.3;
            double shadowH = size * 0.55;
            double shadowX = rect.getCenterX() - shadowW / 2.0;
            double shadowY = rect.getCenterY() + 12 - shadowH / 2.0;
            g2.fill(new Ellipse2D.Double(shadowX, shadowY, shadowW, shadowH));

            if (sprite != null) {
                double angle = Math.toRadians(-angleTo(facingX, facingY, 0, -1));
                AffineTransform old = g2.getTransform();
                g2.translate(rect.getCenterX(), rect.getCenterY());
                g2.rotate(angle);
                g2.drawImage(sprite, -size / 2, -size / 2, null);
                g2.setTransform(old);
            } else {
                g2.setColor(PLAYER_COLOR);
                g2.fill(rect);
            }

            g2.setColor(PLAYER_FACING_COLOR);
            double endX = rect.getCenterX() + facingX * (size * 0.9);
            double endY = rect.getCenterY() + facingY * (size * 0.9);
            g2.setStroke(new BasicStroke(3));
            g2.draw(new Line2D.Double(rect.getCenterX(), rect.getCenterY(), endX, endY));
        }
    }

    // -----------------------------
    // Monster
    // -----------------------------
    private static class Monster {
        Player targetPlayer;
        Rectangle2D.Double rect;
        String typeName;
        double speed;
        double lifespan;

        Monster(Player targetPlayer) {
            this.targetPlayer = targetPlayer;
            this.rect = new Rectangle2D.Double(0, 0, 28, 28);
            pickType();
            spawnAtEdge();
            this.lifespan = randomRange(MONSTER_LIFESPAN_MIN, MONSTER_LIFESPAN_MAX);
        }

        void pickType() {
            int choice = RNG.nextInt(3);
            if (choice == 0) {
                typeName = "Brute (slow)";
                speed = 90;
            } else if (choice == 1) {
                typeName = "Seeker (fast/LOS)";
                speed = 130;
            } else {
                typeName = "Lurker (patient)";
                speed = 70;
            }
        }

        void spawnAtEdge() {
            int side = RNG.nextInt(4);
            double x;
            double y;
            if (side == 0) {
                x = RNG.nextInt(WIDTH + 1);
                y = 0;
            } else if (side == 1) {
                x = RNG.nextInt(WIDTH + 1);
                y = HEIGHT;
            } else if (side == 2) {
                x = 0;
                y = RNG.nextInt(HEIGHT + 1);
            } else {
                x = WIDTH;
                y = RNG.nextInt(HEIGHT + 1);
            }
            rect.x = x - rect.width / 2.0;
            rect.y = y - rect.height / 2.0;
        }

        boolean seesPlayer(boolean hidden, boolean smokeActive) {
            return !(hidden || smokeActive);
        }

        void update(double dt, boolean hidden, boolean smokeActive, boolean playerMoving) {
            if (smokeActive) {
                return;
            }

            double playerX = targetPlayer.rect.getCenterX();
            double playerY = targetPlayer.rect.getCenterY();
            double monsterX = rect.getCenterX();
            double monsterY = rect.getCenterY();
            double distance = distance(playerX, playerY, monsterX, monsterY);
            boolean sees = seesPlayer(hidden, smokeActive);

            if (targetPlayer.lureRect != null && targetPlayer.lureTimer > 0) {
                double lx = targetPlayer.lureRect.getCenterX();
                double ly = targetPlayer.lureRect.getCenterY();
                double dx = lx - monsterX;
                double dy = ly - monsterY;
                double len = Math.sqrt(dx * dx + dy * dy);
                if (len > 1) {
                    dx /= len;
                    dy /= len;
                    monsterX += dx * speed * dt * 0.9;
                    monsterY += dy * speed * dt * 0.9;
                    rect.x = monsterX - rect.width / 2.0;
                    rect.y = monsterY - rect.height / 2.0;
                }
                return;
            }

            if (!sees) {
                double dx = randomRange(-1, 1);
                double dy = randomRange(-1, 1);
                double len = Math.sqrt(dx * dx + dy * dy);
                if (len > 0) {
                    dx /= len;
                    dy /= len;
                }
                monsterX += dx * speed * dt * 0.4;
                monsterY += dy * speed * dt * 0.4;
                rect.x = monsterX - rect.width / 2.0;
                rect.y = monsterY - rect.height / 2.0;
                return;
            }

            double dx = playerX - monsterX;
            double dy = playerY - monsterY;
            double len = Math.sqrt(dx * dx + dy * dy);
            if (len > 0) {
                dx /= len;
                dy /= len;
            }

            if (typeName.startsWith("Lurker")) {
                if (distance > MONSTER_ATTACK_RANGE * 3) {
                    monsterX += dx * speed * dt;
                    monsterY += dy * speed * dt;
                } else {
                    if (playerMoving) {
                        monsterX += dx * speed * dt * 0.7;
                        monsterY += dy * speed * dt * 0.7;
                    } else {
                        monsterX -= dx * speed * dt * 0.4;
                        monsterY -= dy * speed * dt * 0.4;
                    }
                }
            } else if (typeName.startsWith("Seeker")) {
                monsterX += dx * speed * dt;
                monsterY += dy * speed * dt;
            } else {
                monsterX += dx * speed * dt * 0.75;
                monsterY += dy * speed * dt * 0.75;
            }

            rect.x = monsterX - rect.width / 2.0;
            rect.y = monsterY - rect.height / 2.0;
        }

        boolean canAttack(boolean hidden, boolean smokeActive, double distance) {
            if (hidden || smokeActive) {
                return false;
            }
            return distance <= MONSTER_ATTACK_RANGE;
        }

        void draw(Graphics2D g2, BufferedImage sprite) {
            double shadowW = rect.width * 1.2;
            double shadowH = rect.height * 0.5;
            g2.setColor(new Color(0, 0, 0, 80));
            double shadowX = rect.getCenterX() - shadowW / 2.0;
            double shadowY = rect.getCenterY() + 10 - shadowH / 2.0;
            g2.fill(new Ellipse2D.Double(shadowX, shadowY, shadowW, shadowH));

            if (sprite != null) {
                g2.drawImage(sprite, (int) (rect.getCenterX() - rect.width / 2.0), (int) (rect.getCenterY() - rect.height / 2.0), null);
            } else {
                g2.setColor(MONSTER_COLOR);
                g2.fill(rect);
            }
        }
    }

    // -----------------------------
    // Game Panel
    // -----------------------------
    private static class GamePanel extends JPanel implements MouseListener {
        private final JFrame frame;
        private final CommandState commands = new CommandState();
        private final Player player = new Player(WIDTH / 2.0, HEIGHT / 2.0, 32);
        private Monster monster = new Monster(player);

        private double monsterTimer = monster.lifespan;
        private boolean monsterPresent = true;
        private double monsterRespawnTimer = 0.0;

        private final List<ItemPickup> itemPickups = new ArrayList<>();
        private final List<Obstacle> obstacles = new ArrayList<>();
        private double itemTimer = randomRange(ITEM_SPAWN_MIN, ITEM_SPAWN_MAX);
        private double obstacleTimer = randomRange(OBSTACLE_SPAWN_MIN, OBSTACLE_SPAWN_MAX);

        private String currentItem = null;
        private double freezeTimer = 0.0;
        private double freezeCooldownTimer = 0.0;

        private boolean running = true;
        private boolean gameOver = false;
        private double survivalTime = 0.0;
        private int score = 0;
        private int bestScore = 0;
        private boolean showingIntro = true;
        private int introTabIndex = 0;
        private final List<IntroParticle> introParticles = new ArrayList<>();
        private double introAnimTime = 0.0;
        private double lastDt = 0.0;

        private final List<Particle> particles = new ArrayList<>();

        private BufferedImage playerImg;
        private BufferedImage monsterBruteImg;
        private BufferedImage monsterSeekerImg;
        private BufferedImage monsterLurkerImg;
        private BufferedImage itemSwordImg;
        private BufferedImage itemSmokeImg;
        private BufferedImage itemFoodImg;
        private BufferedImage itemArmorImg;
        private BufferedImage obstacleBushImg;
        private BufferedImage obstacleBoxImg;

        private Font font;
        private Font titleFont;
        private Font altFont;

        private long lastTimeNanos;
        private Timer timer;
        private boolean fullscreen = false;

        GamePanel(JFrame frame) {
            this.frame = frame;
            setFocusable(true);
            setPreferredSize(new Dimension(WIDTH, HEIGHT));
            addMouseListener(this);
            setFocusTraversalKeysEnabled(false);
            setBackground(BACKGROUND_COLOR);
            initFonts();
            loadAssets();
            setupKeyBindings();
        }

        void start() {
            lastTimeNanos = System.nanoTime();
            timer = new Timer(1000 / FPS, e -> tick());
            timer.start();
        }

        private void tick() {
            if (!running) {
                return;
            }
            long now = System.nanoTime();
            double dt = (now - lastTimeNanos) / 1_000_000_000.0;
            if (dt > 0.05) {
                dt = 0.05;
            }
            lastDt = dt;
            update(dt);
            repaint();
            lastTimeNanos = now;
        }

        private void initFonts() {
            Font base = new Font("Consolas", Font.PLAIN, 20);
            if (!"Consolas".equalsIgnoreCase(base.getFamily())) {
                base = new Font(Font.MONOSPACED, Font.PLAIN, 20);
            }
            font = base;
            titleFont = base.deriveFont(Font.BOLD, 64f);
            altFont = base.deriveFont(Font.PLAIN, 18f);
        }

        private void loadAssets() {
            playerImg = loadImage(PLAYER_ASSET, player.size, player.size);
            monsterBruteImg = loadImage(MONSTER_BRUTE, 28, 28);
            monsterSeekerImg = loadImage(MONSTER_SEEKER, 28, 28);
            monsterLurkerImg = loadImage(MONSTER_LURKER, 28, 28);
            itemSwordImg = loadImage(ITEM_SWORD, 18, 18);
            itemSmokeImg = loadImage(ITEM_SMOKE, 18, 18);
            itemFoodImg = loadImage(ITEM_FOOD, 18, 18);
            itemArmorImg = loadImage(ITEM_ARMOR, 18, 18);
            obstacleBushImg = loadImage(OBSTACLE_BUSH, 48, 48);
            obstacleBoxImg = loadImage(OBSTACLE_BOX, 48, 48);
        }

        private BufferedImage loadImage(String path, int w, int h) {
            try {
                BufferedImage img = ImageIO.read(new File(path));
                if (img == null) {
                    return null;
                }
                if (img.getWidth() == w && img.getHeight() == h) {
                    return img;
                }
                BufferedImage scaled = new BufferedImage(w, h, BufferedImage.TYPE_INT_ARGB);
                Graphics2D g2 = scaled.createGraphics();
                g2.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
                g2.drawImage(img, 0, 0, w, h, null);
                g2.dispose();
                return scaled;
            } catch (IOException ex) {
                return null;
            }
        }

        private BufferedImage makePlaceholder(int w, int h, Color color) {
            BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_ARGB);
            Graphics2D g2 = img.createGraphics();
            g2.setColor(color);
            g2.fillRoundRect(0, 0, w, h, 6, 6);
            g2.setColor(new Color(255, 255, 255, 80));
            g2.setStroke(new BasicStroke(2));
            g2.drawRoundRect(1, 1, w - 2, h - 2, 6, 6);
            g2.dispose();
            return img;
        }

        private void update(double dt) {
            if (showingIntro) {
                introAnimTime += dt;
                updateIntroParticles(dt);
                return;
            }

            if (gameOver) {
                updateParticles(dt);
                commands.clearOneShots();
                return;
            }

            survivalTime += dt;
            score = (int) Math.floor(survivalTime);
            if (score > bestScore) {
                bestScore = score;
            }

            if (freezeTimer > 0) {
                freezeTimer = Math.max(0, freezeTimer - dt);
            }
            if (freezeCooldownTimer > 0) {
                freezeCooldownTimer = Math.max(0, freezeCooldownTimer - dt);
            }

            itemTimer -= dt;
            if (itemTimer <= 0) {
                spawnItem();
                itemTimer = randomRange(ITEM_SPAWN_MIN, ITEM_SPAWN_MAX);
            }
            obstacleTimer -= dt;
            if (obstacleTimer <= 0) {
                spawnObstacle();
                obstacleTimer = randomRange(OBSTACLE_SPAWN_MIN, OBSTACLE_SPAWN_MAX);
            }

            for (int i = itemPickups.size() - 1; i >= 0; i--) {
                ItemPickup item = itemPickups.get(i);
                item.ttl -= dt;
                if (item.ttl <= 0) {
                    itemPickups.remove(i);
                }
            }
            for (int i = obstacles.size() - 1; i >= 0; i--) {
                Obstacle obs = obstacles.get(i);
                obs.ttl -= dt;
                if (obs.ttl <= 0) {
                    obstacles.remove(i);
                    player.isHidden = false;
                }
            }

            boolean moved = player.update(dt, commands);

            if (moved && RNG.nextDouble() < 0.5) {
                particles.add(new Particle(
                        player.rect.getCenterX(),
                        player.rect.getCenterY() + 8,
                        randomRange(-10, 10),
                        randomRange(-5, 5),
                        randomRange(3, 5),
                        0.5,
                        new Color(120, 120, 140, 110)
                ));
            }

            boolean overlapping = false;
            for (Obstacle obs : obstacles) {
                if (player.rect.intersects(obs.rect)) {
                    overlapping = true;
                    break;
                }
            }
            player.isHidden = commands.hide && overlapping;

            for (int i = itemPickups.size() - 1; i >= 0; i--) {
                ItemPickup item = itemPickups.get(i);
                if (player.rect.intersects(item.rect)) {
                    currentItem = item.kind;
                    itemPickups.remove(i);
                    break;
                }
            }

            if (commands.useItem && currentItem != null) {
                if (currentItem.equals("sword")) {
                    player.swordTimer = SWORD_DURATION;
                } else if (currentItem.equals("smoke")) {
                    player.smokeTimer = SMOKE_DURATION;
                } else if (currentItem.equals("monster_food")) {
                    Rectangle2D.Double lure = new Rectangle2D.Double(0, 0, 18, 18);
                    lure.x = player.rect.getCenterX() - lure.width / 2.0;
                    lure.y = player.rect.getCenterY() - lure.height / 2.0;
                    player.lureRect = lure;
                    player.lureTimer = LURE_DURATION;
                } else if (currentItem.equals("armor")) {
                    player.armorHits = 2;
                }
                currentItem = null;
            }

            if (commands.freeze && freezeCooldownTimer <= 0) {
                freezeTimer = FREEZE_DURATION;
                freezeCooldownTimer = FREEZE_COOLDOWN;
            }

            if (monsterPresent) {
                monsterTimer -= dt;
                if (monsterTimer <= 0) {
                    monsterPresent = false;
                    monsterRespawnTimer = 1.0;
                }
            } else {
                monsterRespawnTimer -= dt;
                if (monsterRespawnTimer <= 0) {
                    spawnMonster();
                }
            }

            if (monsterPresent && monster != null) {
                boolean frozen = freezeTimer > 0;
                if (!frozen) {
                    monster.update(dt, player.isHidden, player.smokeTimer > 0, moved);
                }

                if (player.swordTimer > 0 && player.rect.intersects(monster.rect)) {
                    monsterPresent = false;
                    monsterRespawnTimer = 1.0;
                }

                double dist = distance(player.rect.getCenterX(), player.rect.getCenterY(),
                        monster.rect.getCenterX(), monster.rect.getCenterY());
                if (monster.canAttack(player.isHidden, player.smokeTimer > 0, dist)) {
                    if (player.armorHits > 0) {
                        player.armorHits -= 1;
                        monsterPresent = false;
                        monsterRespawnTimer = 1.0;
                    } else {
                        gameOver = true;
                    }
                }
            }

            if (player.smokeTimer > 0 && RNG.nextDouble() < 0.6) {
                particles.add(new Particle(
                        player.rect.getCenterX() + randomRange(-8, 8),
                        player.rect.getCenterY() + randomRange(-8, 8),
                        randomRange(-12, 12),
                        randomRange(-18, -6),
                        randomRange(6, 10),
                        0.7,
                        new Color(140, 140, 160, 130)
                ));
            }

            updateParticles(dt);
            commands.clearOneShots();
        }

        private void updateParticles(double dt) {
            for (int i = particles.size() - 1; i >= 0; i--) {
                Particle p = particles.get(i);
                p.life -= dt;
                if (p.life <= 0) {
                    particles.remove(i);
                    continue;
                }
                p.x += p.vx * dt;
                p.y += p.vy * dt;
            }
        }

        private void spawnMonster() {
            monster = new Monster(player);
            monsterTimer = monster.lifespan;
            monsterPresent = true;
        }

        private void spawnItem() {
            String[] items = {"sword", "smoke", "monster_food", "armor"};
            String kind = items[RNG.nextInt(items.length)];
            Rectangle2D.Double rect = new Rectangle2D.Double(0, 0, 18, 18);
            rect.x = randomRange(30, WIDTH - 30) - rect.width / 2.0;
            rect.y = randomRange(40, HEIGHT - 40) - rect.height / 2.0;
            itemPickups.add(new ItemPickup(kind, rect, ITEM_LIFETIME));
        }

        private void spawnObstacle() {
            String kind = RNG.nextBoolean() ? "bush" : "box";
            Rectangle2D.Double rect = new Rectangle2D.Double(0, 0, 48, 48);
            rect.x = randomRange(40, WIDTH - 40) - rect.width / 2.0;
            rect.y = randomRange(60, HEIGHT - 60) - rect.height / 2.0;
            double ttl = randomRange(OBSTACLE_LIFETIME_MIN, OBSTACLE_LIFETIME_MAX);
            obstacles.add(new Obstacle(kind, rect, ttl));
        }

        private void updateIntroParticles(double dt) {
            while (introParticles.size() < 50) {
                double x = RNG.nextInt(WIDTH + 1);
                double y = randomRange(HEIGHT * 0.3, HEIGHT - 60);
                double speed = randomRange(10, 25);
                double vx = randomRange(-8, 8);
                double vy = -speed;
                double life = randomRange(2.5, 4.5);
                introParticles.add(new IntroParticle(x, y, vx, vy, life));
            }

            for (int i = introParticles.size() - 1; i >= 0; i--) {
                IntroParticle p = introParticles.get(i);
                p.life -= dt;
                if (p.life <= 0) {
                    introParticles.remove(i);
                    continue;
                }
                p.x += p.vx * dt;
                p.y += p.vy * dt;
            }
        }

        @Override
        protected void paintComponent(Graphics g) {
            super.paintComponent(g);
            Graphics2D g2 = (Graphics2D) g.create();
            g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            g2.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);

            double scale = Math.min(getWidth() / (double) WIDTH, getHeight() / (double) HEIGHT);
            double tx = (getWidth() - WIDTH * scale) / 2.0;
            double ty = (getHeight() - HEIGHT * scale) / 2.0;
            g2.translate(tx, ty);
            g2.scale(scale, scale);

            if (showingIntro) {
                drawIntro(g2);
                g2.dispose();
                return;
            }

            g2.setColor(BACKGROUND_COLOR);
            g2.fillRect(0, 0, WIDTH, HEIGHT);

            for (int y = 0; y < HEIGHT; y += 12) {
                int shade = 8 + (y % 24);
                g2.setColor(new Color(shade, shade, shade + 4, 10));
                g2.fillRect(0, y, WIDTH, 12);
            }

            for (Obstacle obs : obstacles) {
                BufferedImage img = obs.kind.equals("bush") ? obstacleBushImg : obstacleBoxImg;
                if (img == null) {
                    img = makePlaceholder(48, 48, obs.kind.equals("bush") ? new Color(90, 120, 90) : new Color(120, 90, 60));
                }
                g2.drawImage(img, (int) (obs.rect.getCenterX() - 24), (int) (obs.rect.getCenterY() - 24), null);
            }

            for (ItemPickup item : itemPickups) {
                BufferedImage img = null;
                if (item.kind.equals("sword")) {
                    img = itemSwordImg;
                } else if (item.kind.equals("smoke")) {
                    img = itemSmokeImg;
                } else if (item.kind.equals("monster_food")) {
                    img = itemFoodImg;
                } else if (item.kind.equals("armor")) {
                    img = itemArmorImg;
                }
                if (img == null) {
                    img = makePlaceholder(18, 18, new Color(200, 200, 200));
                }
                g2.drawImage(img, (int) (item.rect.getCenterX() - 9), (int) (item.rect.getCenterY() - 9), null);
            }

            if (monsterPresent && monster != null) {
                BufferedImage sprite = null;
                if (monster.typeName.startsWith("Brute")) {
                    sprite = monsterBruteImg;
                } else if (monster.typeName.startsWith("Seeker")) {
                    sprite = monsterSeekerImg;
                } else if (monster.typeName.startsWith("Lurker")) {
                    sprite = monsterLurkerImg;
                }
                monster.draw(g2, sprite);
            }

            for (Particle p : particles) {
                float alpha = (float) Math.max(0.0, Math.min(1.0, p.life / 0.7));
                int a = (int) (Math.min(255, p.color.getAlpha()) * alpha);
                g2.setColor(new Color(p.color.getRed(), p.color.getGreen(), p.color.getBlue(), a));
                double r = Math.max(1, p.radius);
                g2.fill(new Ellipse2D.Double(p.x - r, p.y - r, r * 2, r * 2));
            }

            player.draw(g2, playerImg);
            if (player.lureRect != null && player.lureTimer > 0) {
                g2.setColor(new Color(255, 170, 90));
                g2.setStroke(new BasicStroke(2));
                g2.draw(player.lureRect);
            }

            applyVisionEffect(g2);
            drawUi(g2);

            g2.dispose();
        }

        private void applyVisionEffect(Graphics2D g2) {
            BufferedImage overlay = new BufferedImage(WIDTH, HEIGHT, BufferedImage.TYPE_INT_ARGB);
            Graphics2D dg = overlay.createGraphics();
            dg.setColor(new Color(0, 0, 0, 230));
            dg.fillRect(0, 0, WIDTH, HEIGHT);

            int radius = SMALL_VISION + (player.smokeTimer > 0 ? 40 : 0);
            int[] alphas = {0, 30, 60, 90, 140};
            for (int i = 0; i < alphas.length; i++) {
                int r = Math.max(5, radius - i * 15);
                dg.setColor(new Color(0, 0, 0, alphas[i]));
                dg.setComposite(AlphaComposite.SrcOver);
                dg.fill(new Ellipse2D.Double(player.rect.getCenterX() - r, player.rect.getCenterY() - r, r * 2, r * 2));
            }

            g2.drawImage(overlay, 0, 0, null);
            dg.dispose();
        }

        private void drawUi(Graphics2D g2) {
            g2.setFont(font);
            g2.setColor(new Color(255, 255, 255));
            g2.drawString(String.format("Time: %5.1fs", survivalTime), 14, 28);
            g2.drawString("Score: " + score, 14, 53);
            g2.setColor(new Color(180, 220, 255));
            g2.drawString("Best: " + bestScore, 14, 78);

            g2.setColor(new Color(255, 180, 180));
            String monsterText = "Monster: " + (monsterPresent ? monster.typeName : "None");
            g2.drawString(monsterText, 10, 103);

            g2.setColor(new Color(200, 200, 200));
            g2.drawString("Item: " + (currentItem == null ? "None" : currentItem), 10, 128);

            g2.setColor(new Color(140, 200, 255));
            g2.drawString("Armor: " + player.armorHits + " hits", 10, 153);

            int statusY = 178;
            g2.setColor(new Color(180, 220, 255));
            if (player.swordTimer > 0) {
                g2.drawString(String.format("Sword active %0.1fs", player.swordTimer), 10, statusY);
                statusY += 20;
            }
            if (player.smokeTimer > 0) {
                g2.drawString(String.format("Smoke %0.1fs (monsters blind)", player.smokeTimer), 10, statusY);
                statusY += 20;
            }
            if (freezeTimer > 0) {
                g2.drawString(String.format("Freeze %0.1fs", freezeTimer), 10, statusY);
                statusY += 20;
            } else if (freezeCooldownTimer > 0) {
                g2.drawString(String.format("Freeze CD %0.1fs", freezeCooldownTimer), 10, statusY);
                statusY += 20;
            }

            g2.setFont(altFont);
            g2.setColor(new Color(180, 180, 180));
            g2.drawString("Controls: WASD/Arrows move | Shift run | H hide | E use item | F freeze | R turn | F11 fullscreen", 10, HEIGHT - 30);
            g2.drawString("Items: sword, smoke bomb, monster food (lure), armor", 10, HEIGHT - 12);

            if (gameOver) {
                g2.setFont(font);
                g2.setColor(new Color(255, 80, 80));
                String msg = "You Died! Press Enter/Space to Restart";
                FontMetrics fm = g2.getFontMetrics();
                int x = (WIDTH - fm.stringWidth(msg)) / 2;
                int y = HEIGHT / 2;
                g2.drawString(msg, x, y);
            }
        }

        private void drawIntro(Graphics2D g2) {
            g2.setColor(BACKGROUND_COLOR);
            g2.fillRect(0, 0, WIDTH, HEIGHT);
            drawIntroBackground(g2);

            g2.setFont(titleFont);
            g2.setColor(new Color(255, 220, 180));
            String title = "OH MY GOODNESS";
            int titleX = centerTextX(g2, title);
            g2.drawString(title, titleX, 100);

            g2.setFont(font);
            g2.setColor(new Color(200, 200, 200));
            String subtitle = "Survive the room. One monster at a time.";
            int subtitleX = centerTextX(g2, subtitle);
            g2.drawString(subtitle, subtitleX, 130);

            String prompt = "Press SPACE/ENTER or select Start tab";
            int promptX = centerTextX(g2, prompt);
            g2.setColor(new Color(180, 220, 255));
            g2.drawString(prompt, promptX, HEIGHT - 50);

            Rectangle[] tabRects = getIntroTabRects(g2.getFontMetrics(font));
            String[] labels = {"Start", "Instructions"};
            for (int i = 0; i < tabRects.length; i++) {
                Rectangle rect = tabRects[i];
                boolean selected = i == introTabIndex;
                Color borderColor = selected ? new Color(255, 220, 180) : new Color(100, 100, 100);
                Color fill = selected ? new Color(40, 40, 60) : new Color(25, 25, 35);
                g2.setColor(fill);
                g2.fillRoundRect(rect.x, rect.y, rect.width, rect.height, 4, 4);
                g2.setColor(borderColor);
                g2.setStroke(new BasicStroke(2));
                g2.drawRoundRect(rect.x, rect.y, rect.width, rect.height, 4, 4);
                g2.setColor(borderColor);
                int tx = rect.x + (rect.width - g2.getFontMetrics().stringWidth(labels[i])) / 2;
                int ty = rect.y + rect.height - 8;
                g2.drawString(labels[i], tx, ty);
            }

            g2.setFont(font);
            g2.setColor(new Color(200, 200, 200));
            if (introTabIndex == 1) {
                String[] lines = {
                        "Room: Dark, small vision. One monster roams for 10-30s, then another spawns.",
                        "Monsters: Brute (slow), Seeker (fast/LOS), Lurker (hesitates if you stand still).",
                        "Environmental: Bushes/boxes appear & disappear. Hide (H) inside to break line of sight.",
                        "Items (hold one): sword (spin kill), smoke bomb (invisible), monster food (lure), armor (2 hits).",
                        "Commands: Move WASD/Arrows | Run Shift | Hide H | Use item E | Freeze F | Turn R | Restart Enter/Space",
                        "Voice: omitted in Java version.",
                        "Click the Instructions tab (below Start) to view this help."
                };
                int y = HEIGHT / 2 - 10;
                for (String line : lines) {
                    int x = centerTextX(g2, line);
                    g2.drawString(line, x, y);
                    y += 22;
                }
            } else {
                String[] lines = {
                        "Start Run: Survive as long as you can.",
                        "Pick up any item you touch (replaces current).",
                        "ENTER/SPACE: Start immediately.",
                        "Click the Instructions tab to read how to play."
                };
                int y = HEIGHT / 2 - 10;
                for (String line : lines) {
                    int x = centerTextX(g2, line);
                    g2.drawString(line, x, y);
                    y += 24;
                }
            }
        }

        private void drawIntroBackground(Graphics2D g2) {
            for (int y = 0; y < HEIGHT; y += 4) {
                int shade = (int) (10 + 30 * (y / (double) HEIGHT));
                g2.setColor(new Color(shade, shade, shade + 10));
                g2.fillRect(0, y, WIDTH, 4);
            }

            g2.setColor(new Color(20, 40, 25));
            g2.fillRect(0, (int) (HEIGHT * 0.7), WIDTH, (int) (HEIGHT * 0.3));

            int centerX = (int) (WIDTH * 0.7);
            int centerY = (int) (HEIGHT * 0.55);
            g2.setColor(new Color(40, 60, 50));
            g2.fillOval(centerX - 110, centerY - 110, 220, 220);
            g2.setColor(new Color(25, 35, 30));
            g2.fillOval(centerX - 80, centerY - 80, 160, 160);

            double glowPhase = 0.5 + 0.5 * Math.sin(introAnimTime * 2.2);
            Color glowColor = new Color((int) (60 + 60 * glowPhase), (int) (110 + 60 * glowPhase), (int) (70 + 40 * glowPhase));
            g2.setColor(new Color(80, 140, 90));
            g2.setStroke(new BasicStroke(3));
            g2.drawOval(centerX - 55, centerY - 55, 110, 110);
            g2.setColor(glowColor);
            g2.fillOval(centerX - 35, centerY - 35, 70, 70);

            g2.setColor(new Color(30, 50, 40));
            g2.fillRoundRect(centerX - 60, centerY - 10, 120, 60, 12, 12);
            g2.setColor(new Color(10, 15, 10));
            g2.fillRect(centerX - 45, centerY + 8, 90, 40);

            g2.setColor(new Color(30, 80, 40));
            g2.setStroke(new BasicStroke(3));
            g2.drawLine(centerX - 40, centerY - 60, centerX - 40, centerY - 10);
            g2.drawLine(centerX, centerY - 60, centerX, centerY - 10);
            g2.drawLine(centerX + 40, centerY - 60, centerX + 40, centerY - 10);

            g2.setColor(new Color(25, 20, 20));
            g2.fillRect(centerX - 12, (int) (HEIGHT * 0.7) - 24, 24, 24);
            g2.setColor(new Color(35, 30, 30));
            g2.fillRect(centerX - 8, (int) (HEIGHT * 0.7) - 32, 16, 10);

            g2.setColor(new Color(15, 25, 20));
            for (int x = 0; x < WIDTH; x += 80) {
                g2.fillOval(x, (int) (HEIGHT * 0.78), 90, 40);
            }
            g2.setColor(new Color(10, 18, 15));
            for (int x = 0; x < WIDTH; x += 130) {
                g2.fillOval(x - 30, (int) (HEIGHT * 0.8), 120, 55);
            }

            for (IntroParticle p : introParticles) {
                int alpha = (int) Math.max(40, Math.min(255, 255 * (p.life / p.maxLife)));
                g2.setColor(new Color(180, 220, 120, alpha));
                g2.fillRect((int) p.x, (int) p.y, 4, 4);
            }

            int flickerAlpha = (int) (12 + 8 * Math.sin(introAnimTime * 7));
            g2.setColor(new Color(30, 50, 30, flickerAlpha));
            g2.fillRect(0, 0, WIDTH, HEIGHT);
        }

        private Rectangle[] getIntroTabRects(FontMetrics fm) {
            String[] labels = {"Start", "Instructions"};
            Rectangle[] rects = new Rectangle[labels.length];
            int cx = WIDTH / 2;
            int baseY = HEIGHT / 2 - 70;
            int gap = 48;
            for (int i = 0; i < labels.length; i++) {
                int w = fm.stringWidth(labels[i]);
                int h = fm.getHeight();
                int rectW = w + 40;
                int rectH = h + 12;
                int rectX = cx - rectW / 2;
                int rectY = baseY + i * gap - rectH / 2;
                rects[i] = new Rectangle(rectX, rectY, rectW, rectH);
            }
            return rects;
        }

        private int centerTextX(Graphics2D g2, String text) {
            FontMetrics fm = g2.getFontMetrics();
            return (WIDTH - fm.stringWidth(text)) / 2;
        }

        private void toggleFullscreen() {
            fullscreen = !fullscreen;
            frame.dispose();
            frame.setUndecorated(fullscreen);
            GraphicsDevice device = GraphicsEnvironment.getLocalGraphicsEnvironment().getDefaultScreenDevice();
            if (fullscreen) {
                device.setFullScreenWindow(frame);
            } else {
                device.setFullScreenWindow(null);
                frame.setSize(new Dimension(WIDTH, HEIGHT));
                frame.setLocationRelativeTo(null);
            }
            frame.setVisible(true);
            requestFocusInWindow();
        }

        private void restart() {
            gameOver = false;
            survivalTime = 0.0;
            score = 0;
            currentItem = null;
            freezeTimer = 0.0;
            freezeCooldownTimer = 0.0;
            itemPickups.clear();
            obstacles.clear();
            particles.clear();
            player.rect.x = WIDTH / 2.0 - player.size / 2.0;
            player.rect.y = HEIGHT / 2.0 - player.size / 2.0;
            player.facingX = 0;
            player.facingY = -1;
            player.isHidden = false;
            player.armorHits = 0;
            player.smokeTimer = 0.0;
            player.swordTimer = 0.0;
            player.lureRect = null;
            player.lureTimer = 0.0;
            spawnMonster();
        }

        @Override
        public void mouseClicked(MouseEvent e) {
            if (!showingIntro) {
                return;
            }
            FontMetrics fm = getFontMetrics(font);
            Rectangle[] rects = getIntroTabRects(fm);
            Point2D.Double world = toWorldPoint(e.getPoint());
            for (int i = 0; i < rects.length; i++) {
                if (rects[i].contains(world)) {
                    introTabIndex = i;
                    if (i == 0) {
                        showingIntro = false;
                    }
                    break;
                }
            }
        }

        @Override
        public void mousePressed(MouseEvent e) { }

        @Override
        public void mouseReleased(MouseEvent e) { }

        @Override
        public void mouseEntered(MouseEvent e) { }

        @Override
        public void mouseExited(MouseEvent e) { }

        private void setupKeyBindings() {
            InputMap im = getInputMap(JComponent.WHEN_IN_FOCUSED_WINDOW);
            ActionMap am = getActionMap();

            bind(im, am, "pressed W", () -> onMovePress(Direction.UP));
            bind(im, am, "released W", () -> onMoveRelease(Direction.UP));
            bind(im, am, "pressed UP", () -> onMovePress(Direction.UP));
            bind(im, am, "released UP", () -> onMoveRelease(Direction.UP));

            bind(im, am, "pressed S", () -> onMovePress(Direction.DOWN));
            bind(im, am, "released S", () -> onMoveRelease(Direction.DOWN));
            bind(im, am, "pressed DOWN", () -> onMovePress(Direction.DOWN));
            bind(im, am, "released DOWN", () -> onMoveRelease(Direction.DOWN));

            bind(im, am, "pressed A", () -> onMovePress(Direction.LEFT));
            bind(im, am, "released A", () -> onMoveRelease(Direction.LEFT));
            bind(im, am, "pressed LEFT", () -> onMovePress(Direction.LEFT));
            bind(im, am, "released LEFT", () -> onMoveRelease(Direction.LEFT));

            bind(im, am, "pressed D", () -> onMovePress(Direction.RIGHT));
            bind(im, am, "released D", () -> onMoveRelease(Direction.RIGHT));
            bind(im, am, "pressed RIGHT", () -> onMovePress(Direction.RIGHT));
            bind(im, am, "released RIGHT", () -> onMoveRelease(Direction.RIGHT));

            bind(im, am, "pressed SHIFT", () -> commands.run = true);
            bind(im, am, "released SHIFT", () -> commands.run = false);
            bind(im, am, "pressed H", () -> commands.hide = true);
            bind(im, am, "released H", () -> commands.hide = false);
            bind(im, am, "pressed E", () -> { if (!showingIntro && !gameOver) { commands.useItem = true; } });
            bind(im, am, "pressed F", () -> { if (!showingIntro && !gameOver) { commands.freeze = true; } });
            bind(im, am, "pressed R", () -> { if (!showingIntro && !gameOver) { commands.turnAroundRequested = true; } });
            bind(im, am, "pressed F11", this::toggleFullscreen);

            bind(im, am, "pressed ENTER", this::handlePrimaryAction);
            bind(im, am, "pressed SPACE", this::handlePrimaryAction);
        }

        private void handlePrimaryAction() {
            if (showingIntro) {
                showingIntro = false;
            } else if (gameOver) {
                restart();
            }
        }

        private void onMovePress(Direction dir) {
            if (showingIntro) {
                if (dir == Direction.UP) {
                    introTabIndex = Math.max(0, introTabIndex - 1);
                } else if (dir == Direction.DOWN) {
                    introTabIndex = Math.min(1, introTabIndex + 1);
                }
                return;
            }
            if (gameOver) {
                return;
            }
            switch (dir) {
                case UP:
                    commands.moveUp = true;
                    break;
                case DOWN:
                    commands.moveDown = true;
                    break;
                case LEFT:
                    commands.moveLeft = true;
                    break;
                case RIGHT:
                    commands.moveRight = true;
                    break;
            }
        }

        private void onMoveRelease(Direction dir) {
            if (showingIntro || gameOver) {
                return;
            }
            switch (dir) {
                case UP:
                    commands.moveUp = false;
                    break;
                case DOWN:
                    commands.moveDown = false;
                    break;
                case LEFT:
                    commands.moveLeft = false;
                    break;
                case RIGHT:
                    commands.moveRight = false;
                    break;
            }
        }

        private void bind(InputMap im, ActionMap am, String key, Runnable action) {
            im.put(KeyStroke.getKeyStroke(key), key);
            am.put(key, new AbstractAction() {
                @Override
                public void actionPerformed(ActionEvent e) {
                    action.run();
                }
            });
        }

        private Point2D.Double toWorldPoint(Point point) {
            double scale = Math.min(getWidth() / (double) WIDTH, getHeight() / (double) HEIGHT);
            double tx = (getWidth() - WIDTH * scale) / 2.0;
            double ty = (getHeight() - HEIGHT * scale) / 2.0;
            double worldX = (point.x - tx) / scale;
            double worldY = (point.y - ty) / scale;
            return new Point2D.Double(worldX, worldY);
        }
    }

    private enum Direction {
        UP,
        DOWN,
        LEFT,
        RIGHT
    }

    // -----------------------------
    // Utilities
    // -----------------------------
    private static double randomRange(double min, double max) {
        return min + RNG.nextDouble() * (max - min);
    }

    private static double distance(double x1, double y1, double x2, double y2) {
        double dx = x1 - x2;
        double dy = y1 - y2;
        return Math.sqrt(dx * dx + dy * dy);
    }

    private static double angleTo(double ax, double ay, double bx, double by) {
        double dot = ax * bx + ay * by;
        double det = ax * by - ay * bx;
        return Math.toDegrees(Math.atan2(det, dot));
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            JFrame frame = new JFrame("Oh My Goodness (Java)");
            GamePanel panel = new GamePanel(frame);
            frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
            frame.setContentPane(panel);
            frame.pack();
            frame.setResizable(true);
            frame.setExtendedState(JFrame.MAXIMIZED_BOTH);
            frame.setLocationRelativeTo(null);
            frame.setVisible(true);
            panel.requestFocusInWindow();
            panel.start();
        });
    }
}
